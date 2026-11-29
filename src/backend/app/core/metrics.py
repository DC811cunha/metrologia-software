"""Métricas para o Prometheus (ADR-017).

Duas fontes, expostas em `GET /metrics` (que só existe na rede interna do Docker Compose: o Caddy encaminha
apenas `/api/*` e `/health` ao backend, então o endereço não é alcançável pela internet):

1. Métricas HTTP por rota (requisições, latência, erros) — geradas por `prometheus-fastapi-instrumentator`;
2. Métricas de negócio e da fila — lidas na hora da coleta por `BusinessMetricsCollector`. Ficam no banco (e no
   Redis) porque a análise assíncrona roda no worker Celery, outro processo: um contador em memória da API nunca
   veria essas análises.

Nunca levantam exceção: se o banco ou o Redis estiverem fora, a métrica correspondente some desta coleta (e o
painel mostra a lacuna) em vez de derrubar o `/metrics`.
"""

import logging
from collections.abc import Callable, Iterable

import redis
from fastapi import FastAPI
from prometheus_client import REGISTRY
from prometheus_client.core import GaugeMetricFamily, Metric
from prometheus_client.registry import Collector
from prometheus_fastapi_instrumentator import Instrumentator
from redis.exceptions import RedisError
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import session as db_session
from app.models.analysis import Analysis, AnalysisStatus
from app.models.report import Report
from app.models.repository import Repository
from app.models.user import User

logger = logging.getLogger(__name__)

# Fila padrão do Celery (o projeto não define outra): cada tarefa pendente é um item da lista no Redis.
CELERY_QUEUE_KEY = "celery"
_REDIS_TIMEOUT_S = 2


class BusinessMetricsCollector(Collector):
    """Contagens de negócio (usuários, repositórios, análises por status, relatórios) e tamanho da fila."""

    def __init__(self, session_factory: Callable[[], Session] | None = None) -> None:
        self._session_factory = session_factory

    def describe(self) -> Iterable[Metric]:
        # Vazio de propósito: sem `describe`, o registro chamaria `collect()` ao registrar (consultaria o banco e o
        # Redis já na importação do módulo).
        return []

    def collect(self) -> Iterable[Metric]:
        yield from self._database_metrics()
        yield from self._queue_metrics()

    def _database_metrics(self) -> Iterable[Metric]:
        # `db_session.SessionLocal` é resolvido a cada coleta (e não importado) para os testes poderem trocá-lo.
        factory = self._session_factory or db_session.SessionLocal
        try:
            with factory() as db:
                rows = db.execute(select(Analysis.status, func.count()).group_by(Analysis.status)).all()
                by_status: dict[AnalysisStatus, int] = {status: count for status, count in rows}
                users = db.scalar(select(func.count()).select_from(User)) or 0
                repositories = db.scalar(select(func.count()).select_from(Repository)) or 0
                reports = db.scalar(select(func.count()).select_from(Report)) or 0
        except SQLAlchemyError:
            logger.warning("Métricas de negócio indisponíveis: falha ao consultar o banco", exc_info=True)
            return

        analyses = GaugeMetricFamily(
            "softmeter_analyses", "Análises registradas, por status", labels=["status"]
        )
        for status in AnalysisStatus:
            analyses.add_metric([status.value], float(by_status.get(status, 0)))
        yield analyses

        for name, description, value in (
            ("softmeter_users", "Usuários cadastrados", users),
            ("softmeter_repositories", "Repositórios cadastrados", repositories),
            ("softmeter_reports", "Relatórios PDF gerados", reports),
        ):
            gauge = GaugeMetricFamily(name, description)
            gauge.add_metric([], float(value))
            yield gauge

    def _queue_metrics(self) -> Iterable[Metric]:
        try:
            client = redis.Redis.from_url(
                settings.redis_url, socket_timeout=_REDIS_TIMEOUT_S, socket_connect_timeout=_REDIS_TIMEOUT_S
            )
            try:
                length = client.llen(CELERY_QUEUE_KEY)
            finally:
                client.close()
        except (RedisError, OSError):
            logger.warning("Métrica da fila indisponível: falha ao consultar o Redis", exc_info=True)
            return
        gauge = GaugeMetricFamily("softmeter_celery_queue_length", "Tarefas de análise esperando na fila do Celery")
        gauge.add_metric([], float(length))  # type: ignore[arg-type]
        yield gauge


def setup_metrics(app: FastAPI) -> None:
    """Instrumenta a API e expõe `/metrics` (fora do esquema OpenAPI). Chamar uma única vez, na criação do app."""
    try:
        REGISTRY.register(BusinessMetricsCollector())
    except ValueError:  # já registrado (recarga do módulo no `--reload`)
        logger.debug("BusinessMetricsCollector já registrado")
    Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(
        app, endpoint="/metrics", include_in_schema=False
    )
