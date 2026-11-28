"""Historial local de recibos confirmados, separado por dispositivo."""
import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from decimal import Decimal
from pathlib import Path


class PedidoHistory:
    def __init__(self, path, device):
        self.path = Path(path)
        self.device = device

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        try:
            db.execute("""CREATE TABLE IF NOT EXISTS pedidos (
                dispositivo TEXT NOT NULL, id INTEGER NOT NULL, granja TEXT NOT NULL,
                fecha TEXT NOT NULL, lineas TEXT NOT NULL, registrado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (dispositivo, id)
            )""")
        except sqlite3.Error:
            db.close()
            raise
        return db

    def record(self, pedido_id, granja, fecha, lineas):
        with closing(self._connect()) as db, db:
            db.execute(
                """INSERT INTO pedidos (dispositivo, id, granja, fecha, lineas)
                   VALUES (?, ?, ?, ?, ?) ON CONFLICT (dispositivo, id) DO NOTHING""",
                (self.device, pedido_id, granja, fecha, json.dumps(lineas, allow_nan=False)),
            )

    def summary(self, granja=None):
        with closing(self._connect()) as db:
            filas = db.execute(
                """SELECT granja, lineas FROM pedidos
                   WHERE dispositivo = ? AND (? IS NULL OR granja = ?)""",
                (self.device, granja, granja),
            ).fetchall()
        granjas = defaultdict(int)
        piensos = defaultdict(lambda: [0, Decimal(0)])
        preferencias = defaultdict(lambda: defaultdict(lambda: [0, Decimal(0)]))
        for codigo, lineas in filas:
            granjas[codigo] += 1
            por_pedido = defaultdict(Decimal)
            for linea in json.loads(lineas):
                por_pedido[linea['pienso']] += Decimal(str(linea['kilos']))
            for pienso, kilos in por_pedido.items():
                piensos[pienso][0] += 1
                piensos[pienso][1] += kilos
                preferencias[codigo][pienso][0] += 1
                preferencias[codigo][pienso][1] += kilos
        return {'total': len(filas), 'granjas': dict(granjas), 'piensos': dict(piensos),
                'preferencias': {codigo: dict(fichas) for codigo, fichas in preferencias.items()}}
