"""Integración HTTP de la plantilla, con configuración y Brain simulados."""
from copy import deepcopy
from datetime import datetime
import importlib
import sys
import types
from unittest.mock import Mock

import pytest


@pytest.fixture
def backend(monkeypatch):
    """Importa Flask sin credenciales reales ni registro de dispositivos."""
    config = types.ModuleType('config')
    for key, value in {'AUTO_REGISTER_ON_STARTUP': False, 'BRAIN_BASE_URL': 'http://brain.invalid',
                       'BRAIN_TOKEN': 'test-only', 'DEVICE_ID': 'test-device',
                       'HTTP_TIMEOUT_SECONDS': 1, 'LOCAL_PORT': 5000,
                       'PUBLIC_ENDPOINT_URL': 'http://backend.invalid/agent'}.items():
        setattr(config, key, value)
    monkeypatch.setitem(sys.modules, 'config', config)
    previous = sys.modules.pop('app', None)
    module = importlib.import_module('app')
    module.app.config.update(TESTING=True)
    monkeypatch.setattr(module.requests, 'get', Mock(side_effect=AssertionError('Red no permitida')))
    monkeypatch.setattr(module.requests, 'post', Mock(side_effect=AssertionError('Red no permitida')))
    yield module, module.app.test_client()
    sys.modules.pop('app', None)
    if previous is not None:
        sys.modules['app'] = previous


def test_health_no_registra_dispositivo(backend):
    module, client = backend
    result = client.get('/health')
    assert result.status_code == 200
    assert result.json['ok'] is True
    module.requests.post.assert_not_called()


def test_peticion_sin_texto_no_llama_llm(backend, monkeypatch):
    module, client = backend
    llm = Mock(side_effect=AssertionError('No debe llamar al LLM'))
    monkeypatch.setattr(module, 'call_llm_json', llm)
    assert client.post('/agent', json={'selected_agent': 'PedidoPienso'}).status_code == 200
    llm.assert_not_called()


def test_llm_recibe_fecha_y_hora_local_de_madrid(backend, monkeypatch):
    module, client = backend
    clock = Mock()
    clock.now.return_value = datetime(2027, 1, 6, 0, 5, tzinfo=module.MADRID)
    monkeypatch.setattr(module, 'datetime', clock)
    llm = Mock(return_value={'ModelName': 'Recordatorios', 'ModelParms': {}})
    monkeypatch.setattr(module, 'call_llm_json', llm)

    result = client.post('/agent', json={'selected_agent': 'Recordatorios', 'user_text': 'Quiero una alarma'})

    assert result.status_code == 200
    clock.now.assert_called_once_with(module.MADRID)
    assert llm.call_args.kwargs['prompt_text'].startswith('Fecha y hora actual en Europe/Madrid: 2027-01-06 00:05:00')


def test_agente_desconocido_cierra_sin_efectos(backend):
    _, client = backend
    result = client.post('/agent', json={'selected_agent': 'desconocido', 'user_text': 'hola'})
    assert result.status_code == 200
    assert result.json['delete_conversation'] is True


def _pedido_api():
    api = {
        'get_farms': Mock(return_value={'farms': [{'Granja': '0009', 'Nombre': 'Los Olivos', 'Vigente': True, 'TipoGranja': 'MADRES'}]}),
        'get_farm': Mock(return_value={'farm': {'Granja': '0009', 'Nombre': 'Los Olivos', 'Vigente': True, 'TipoGranja': 'MADRES'}}),
        'get_farm_lots': Mock(return_value={'lots': [{'Granja': '0009', 'Lote': '01', 'Estado': True}]}),
        'get_farm_silos': Mock(return_value={'silos': [{'Granja': '0009', 'Silo': 1, 'Capacidad': 10000}]}),
        'get_farm_program': Mock(return_value={'program': {'program_type': 'MADRES', 'farm': {'Granja': '0009'}, 'rows': [{'Granja': '0009', 'Silo': 1, 'Pienso': 'M-01', 'Descripcion': 'Madres'}]}}),
        'get_piensos': Mock(return_value={'piensos': [{'Pienso': 'M-01', 'Descripcion': 'Madres', 'Principal': True, 'Medicado': False, 'Etapa': None}]}),
        'create_pedido': Mock(return_value={'pedido': {'pedido_id': 71}}),
    }

    for helper, key in [('get_farms', 'farms'), ('get_farm_lots', 'lots'), ('get_farm_silos', 'silos'), ('get_piensos', 'piensos')]:
        api[helper].return_value['count'] = len(api[helper].return_value[key])
    return api


def test_pedido_completo_por_http_exige_confirmacion_vigente(backend, monkeypatch):
    module, client = backend
    api = _pedido_api()
    monkeypatch.setattr(module, 'build_pedido_pienso_brain_api', lambda: api)
    proposal = {'ModelName': 'PedidoPienso', 'ModelParms': {'Estado': 'PP_CREATE', 'Validado': 'Si', 'Pedido': [{
        'Granja': '0009', 'FechaPedido': '20990115', 'LoteGranja': '01',
        'Lineas': [{'Pienso': 'M-01', 'LineasPienso': [{'Silo': '1', 'Kilos': 6000}]}], 'Observaciones': 'Puerta norte'}]}}
    monkeypatch.setattr(module, 'call_llm_json', lambda **_: deepcopy(proposal))
    first = client.post('/agent', json={'selected_agent': 'PedidoPienso', 'user_text': 'Quiero 6000 kilos'})
    assert first.status_code == 200
    assert first.json['agent_state']['ModelParms']['Estado'] == 'PP_CONFIRM'
    api['create_pedido'].assert_not_called()
    second = client.post('/agent', json={'selected_agent': 'PedidoPienso', 'user_text': 'sí', 'previous_state': first.json['agent_state']})
    assert second.status_code == 200
    api['create_pedido'].assert_called_once()
    assert second.json['delete_conversation'] is True
    sent = api['create_pedido'].call_args.kwargs
    assert sent['granja'] == '0009'
    assert sent['observaciones'] == 'Puerta norte'
    assert sent['lines'] == [{'pienso': 'M-01', 'kilos': 6000, 'silo': '1'}]


def test_alarma_sin_texto_por_http(backend, monkeypatch):
    module, client = backend
    create = Mock(return_value={'reminder': {'reminder_id': 'R-1'}})
    monkeypatch.setattr(module, 'build_recordatorios_brain_api', lambda: {'create_reminder': create})
    proposal = {'ModelName': 'Recordatorios', 'ModelParms': {'Estado': 'REM_CREATE', 'Validado': 'Si', 'Reminder': {
        'ReminderId': '', 'Texto': '', 'Fecha': '15-01-2099', 'Hora': '10:00', 'Tono': 'tono3'}}}
    monkeypatch.setattr(module, 'call_llm_json', lambda **_: deepcopy(proposal))
    first = client.post('/agent', json={'selected_agent': 'Recordatorios', 'user_text': 'Quiero una alarma'})
    assert first.status_code == 200
    assert first.json['agent_state']['ModelParms']['Estado'] == 'REM_CONFIRM'
    create.assert_not_called()
    second = client.post('/agent', json={'selected_agent': 'Recordatorios', 'user_text': 'confirmo', 'previous_state': first.json['agent_state']})
    assert second.status_code == 200
    create.assert_called_once()
    assert create.call_args.kwargs['text'] == ''
    assert create.call_args.kwargs['tone'] == 'tono3'
    assert second.json['delete_conversation'] is True


@pytest.mark.parametrize('name', ['PedidoPienso', 'Recordatorios'])
def test_salida_por_http_no_necesita_datos_completos(backend, monkeypatch, name):
    module, client = backend
    llm = Mock(side_effect=AssertionError('Salir no necesita llamar al LLM'))
    monkeypatch.setattr(module, 'call_llm_json', llm)
    result = client.post('/agent', json={'selected_agent': name, 'user_text': 'salir'})
    assert result.status_code == 200
    assert result.json['delete_conversation'] is True
    module.requests.post.assert_not_called()
    llm.assert_not_called()


@pytest.mark.parametrize('payload', [[], ['texto'], 42, 'texto', {'user_text': {}}, {'user_text': 'hola', 'selected_agent': []}])
def test_payload_http_invalido_se_rechaza_sin_llm(backend, monkeypatch, payload):
    module, client = backend
    llm = Mock(side_effect=AssertionError('No debe llamar al LLM'))
    monkeypatch.setattr(module, 'call_llm_json', llm)
    result = client.post('/agent', json=payload)
    assert result.status_code == 400
    llm.assert_not_called()


def test_parte_por_voz_confirma_una_vez_y_se_resuelve_en_el_panel(backend, monkeypatch, tmp_path):
    module, client = backend
    monkeypatch.setenv("NANOTEAM_INCIDENCIAS_DB", str(tmp_path / "partes.sqlite3"))
    llm = Mock(side_effect=AssertionError("El parte guiado no llama al LLM"))
    monkeypatch.setattr(module, "call_llm_json", llm)

    def turn(text, previous=None):
        response = client.post("/agent", json={
            "selected_agent": "Recordatorios", "user_text": text, "previous_state": previous,
        })
        assert response.status_code == 200
        return response.json

    entry = turn("Quiero anotar un recordatorio.")
    assert "fecha y la hora" in entry["reply"]
    assert "anota una incidencia" in entry["reply"]
    assert entry["agent_state"]["ModelName"] == "Recordatorios"
    start = turn("Anoto una incidencia.", entry["agent_state"])
    assert start["agent_state"]["ModelName"] == "Recordatorios"
    assert start["agent_state"]["ModelParms"]["AgenteInterno"] == "Incidencias"
    place = turn("Granja 9, nave 2", start["agent_state"])
    summary = turn("El bebedero pierde agua", place["agent_state"])
    assert "Granja 9, nave 2" in summary["voice_reply"]
    assert client.get("/incidencias/datos").json["incidents"] == []
    closed = turn("salir", summary["agent_state"])
    assert closed["delete_conversation"] is True
    assert client.get("/incidencias/datos").json["incidents"] == []

    start = turn("anota una incidencia")
    place = turn("Granja 9, nave 2", start["agent_state"])
    summary = turn("El bebedero pierde agua", place["agent_state"])
    corrected = turn("corregir", summary["agent_state"])
    assert "dónde" in corrected["reply"].lower()
    assert client.get("/incidencias/datos").json["incidents"] == []

    place = turn("Granja 9, nave 3", corrected["agent_state"])
    summary = turn("El bebedero pierde agua", place["agent_state"])
    ambiguous = turn("sí, pero espera", summary["agent_state"])
    assert ambiguous["delete_conversation"] is False
    assert client.get("/incidencias/datos").json["incidents"] == []
    result = turn("confirmo", ambiguous["agent_state"])
    assert result["delete_conversation"] is True
    assert result["agent_state"]["ModelParms"] == {}
    assert turn("confirmo", ambiguous["agent_state"]) == result

    page = client.get("/incidencias")
    assert page.status_code == 200
    assert b"Registro de partes" in page.data
    parts = client.get("/incidencias/datos").json["incidents"]
    assert len(parts) == 1
    assert parts[0]["location"] == "Granja 9, nave 3"
    assert parts[0]["resolved_at"] is None
    url = f"/incidencias/{parts[0]['id']}/resolver"
    assert client.post(url, json={}).status_code == 200
    resolved = client.get("/incidencias/datos").json["incidents"][0]
    assert resolved["resolved_at"]
    assert client.post(url, json={}).status_code == 200
    assert client.get("/incidencias/datos").json["incidents"][0] == resolved
    llm.assert_not_called()


@pytest.mark.parametrize("options", [
    {"base_url": "https://public.example"},
    {"headers": {"X-Forwarded-For": "203.0.113.10"}},
    {"environ_overrides": {"REMOTE_ADDR": "203.0.113.10"}},
])
def test_panel_no_se_sirve_desde_el_tunel(backend, options):
    _, client = backend
    assert client.get("/incidencias", **options).status_code == 404
    assert client.get("/incidencias/datos", **options).status_code == 404
    assert client.post("/incidencias/1/resolver", json={}, **options).status_code == 404
