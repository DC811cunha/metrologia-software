"""Métricas do Prometheus (ADR-017): coletor de negócio, endpoint /metrics e a regra de nunca derrubar a coleta."""

import pytest
from prometheus_client.parser import text_string_to_metric_families
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

from app.core import metrics as metrics_module
from app.core.metrics import BusinessMetricsCollector
from app.models.analysis import Analysis, AnalysisStatus
from app.models.repository import Repository
from app.models.user import User
from tests.conftest import TestingSessionLocal


class _FakeRedis:
    def __init__(self, length: int = 0, error: Exception | None = None) -> None:
        self._length = length
        self._error = error

    def llen(self, key: str) -> int:
        assert key == metrics_module.CELERY_QUEUE_KEY
        if self._error:
            raise self._error
        return self._length

    def close(self) -> None:
        pass


@pytest.fixture()
def fake_redis(monkeypatch):
    def install(length: int = 0, error: Exception | None = None) -> None:
        monkeypatch.setattr(
            metrics_module.redis.Redis, "from_url", lambda *a, **k: _FakeRedis(length, error)
        )

    install()
    return install


def _samples(collector: BusinessMetricsCollector) -> dict[tuple[str, tuple], float]:
    result: dict[tuple[str, tuple], float] = {}
    for family in collector.collect():
        for sample in family.samples:
            result[(sample.name, tuple(sorted(sample.labels.items())))] = sample.value
    return result


def _seed(db) -> None:
    user = User(email="a@exemplo.com", password_hash="x")
    db.add(user)
    db.flush()
    repo = Repository(usuario_id=user.id, url="https://github.com/o/r", owner_nome="o")
    db.add(repo)
    db.flush()
    db.add_all(
        [
            Analysis(repositorio_id=repo.id, status=AnalysisStatus.CONCLUIDA),
            Analysis(repositorio_id=repo.id, status=AnalysisStatus.CONCLUIDA),
            Analysis(repositorio_id=repo.id, status=AnalysisStatus.FALHOU),
        ]
    )
    db.commit()


def test_coletor_conta_analises_por_status_usuarios_e_repositorios(db_session, fake_redis):
    _seed(db_session)
    fake_redis(length=3)

    samples = _samples(BusinessMetricsCollector(TestingSessionLocal))

    assert samples[("softmeter_analyses", (("status", "concluida"),))] == 2
    assert samples[("softmeter_analyses", (("status", "falhou"),))] == 1
    # Status sem nenhuma análise aparecem com zero (a série não some do painel).
    assert samples[("softmeter_analyses", (("status", "pendente"),))] == 0
    assert samples[("softmeter_analyses", (("status", "processando"),))] == 0
    assert samples[("softmeter_users", ())] == 1
    assert samples[("softmeter_repositories", ())] == 1
    assert samples[("softmeter_reports", ())] == 0
    assert samples[("softmeter_celery_queue_length", ())] == 3


def test_banco_fora_do_ar_nao_derruba_a_coleta(fake_redis):
    def broken_session():
        raise OperationalError("SELECT 1", {}, Exception("banco fora do ar"))

    samples = _samples(BusinessMetricsCollector(broken_session))

    assert not any(name.startswith("softmeter_analyses") for name, _ in samples)
    # A métrica da fila é independente do banco e continua sendo publicada.
    assert samples[("softmeter_celery_queue_length", ())] == 0


def test_redis_fora_do_ar_nao_derruba_a_coleta(db_session, fake_redis):
    _seed(db_session)
    fake_redis(error=RedisError("redis fora do ar"))

    samples = _samples(BusinessMetricsCollector(TestingSessionLocal))

    assert ("softmeter_celery_queue_length", ()) not in samples
    assert samples[("softmeter_users", ())] == 1


def test_endpoint_metrics_expoe_http_e_negocio(client, db_session, fake_redis, monkeypatch):
    _seed(db_session)
    monkeypatch.setattr(metrics_module.db_session, "SessionLocal", TestingSessionLocal)
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    names = {family.name for family in text_string_to_metric_families(response.text)}
    assert "http_requests" in names  # contador HTTP do instrumentator (o parser remove o sufixo _total)
    assert "http_request_duration_seconds" in names
    assert "softmeter_analyses" in names
    assert "softmeter_users" in names


def test_metrics_fica_fora_da_documentacao_da_api(client):
    assert "/metrics" not in client.get("/openapi.json").json()["paths"]
