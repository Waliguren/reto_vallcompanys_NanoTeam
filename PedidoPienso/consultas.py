"""Consultas sin efectos sobre el pedido en curso."""
import re


ESTADOS = {
    'PP_INFO_FARMS', 'PP_INFO_SILOS', 'PP_INFO_PROGRAM', 'PP_INFO_PEDIDO',
    'PP_INFO_CATALOG', 'PP_INFO_HISTORY', 'PP_INFO_TOP', 'PP_INFO_PREFERENCES',
}


def tipo_consulta(texto, propuesta, consulta_generica):
    texto = re.split(r'\b(?:observaciones?|con (?:el )?texto|que diga)\b', texto, maxsplit=1, flags=re.IGNORECASE)[0]
    if re.search(r'\b(?:preferencias?|piensos? preferidos?)\b', texto, re.IGNORECASE):
        return 'PP_INFO_PREFERENCES'
    if re.search(r'\b(?:top|ranking|m[aá]s demandados?|m[aá]s pedidos?)\b', texto, re.IGNORECASE):
        return 'PP_INFO_TOP'
    if re.search(r'\b(?:historial|cu[aá]ntos pedidos|n[uú]mero de pedidos)\b', texto, re.IGNORECASE):
        return 'PP_INFO_HISTORY'
    estado = propuesta.get('Estado') if isinstance(propuesta, dict) else None
    if isinstance(estado, str) and estado in ESTADOS:
        return estado
    if not consulta_generica:
        return None
    if re.search(r'\b(?:compatibles?|programa|etapa|m[aá]ximo|cantidad|puedo (?:pedir|enviar|mandar))\b', texto, re.IGNORECASE):
        return 'PP_INFO_PROGRAM'
    if re.search(r'\bsilos?\b', texto, re.IGNORECASE):
        return 'PP_INFO_SILOS'
    if re.search(r'\bpiensos?\b', texto, re.IGNORECASE):
        return 'PP_INFO_CATALOG'
    if re.search(r'\bgranjas?\b', texto, re.IGNORECASE):
        return 'PP_INFO_FARMS'
    return 'PP_INFO_PEDIDO'


def filtros(texto, propuesta):
    datos = propuesta.get('Consulta') if isinstance(propuesta, dict) else None
    campos = {k: v.strip() for k, v in datos.items()
              if k in {'Granja', 'Pienso', 'Silo'} and isinstance(v, str) and v.strip()} if isinstance(datos, dict) else {}
    if re.search(r'\b(?:cada granja|todas las granjas|por granja)\b', texto, re.IGNORECASE):
        campos['Todas'] = True
    for campo, patron in (
        ('Granja', r'\bgranja\s+(?:n[uú]mero\s+)?([0-9]+)\b'),
        ('Silo', r'\bsilo\s+(?:n[uú]mero\s+)?([0-9]+)\b'),
    ):
        candidatos = set(re.findall(patron, texto, re.IGNORECASE))
        if len(candidatos) == 1:
            campos[campo] = candidatos.pop()
    return campos


def _ranking(piensos):
    return sorted(piensos.items(), key=lambda par: (-par[1][0], -par[1][1], par[0]))


def responder(estado, campos, borrador, validador, historial):
    if estado == 'PP_INFO_FARMS':
        granjas = validador.granjas_vigentes()
        return ('Granjas vigentes: ' + '; '.join(f'{codigo} {nombre}' for codigo, nombre in granjas)
                + '.') if granjas else 'No hay granjas vigentes.'
    if estado == 'PP_INFO_CATALOG':
        catalogo = validador.catalogo()
        return ('Catálogo: ' + '; '.join(f'{codigo} {datos[0]}' for codigo, datos in sorted(catalogo.items()))
                + '. Para saber cuáles puedes pedir, dime la granja.') if catalogo else 'El catálogo está vacío.'

    referencia = campos.get('Granja') or (borrador or {}).get('Granja')
    todas = estado == 'PP_INFO_PREFERENCES' and campos.get('Todas')
    if estado in {'PP_INFO_SILOS', 'PP_INFO_PROGRAM', 'PP_INFO_PREFERENCES'} and not (referencia or todas):
        return '¿Para qué granja? Dime su nombre o código.'
    if estado == 'PP_INFO_SILOS':
        granja, silos = validador.silos(referencia)
        detalle = ', '.join(f'silo {silo}: {capacidad} kg' for silo, capacidad in silos.items())
        return f'Capacidad máxima en la granja {granja}: {detalle}.' if silos else f'La granja {granja} no tiene silos.'
    if estado == 'PP_INFO_PROGRAM':
        granja, opciones = validador.compatibilidad(referencia, campos.get('Silo'), campos.get('Pienso'))
        agrupadas = {}
        for silo, pienso, kilos in opciones:
            agrupadas.setdefault(pienso, []).append(f'silo {silo}, {kilos} kg')
        if not agrupadas:
            return f'No hay piensos compatibles con esa selección en la granja {granja}.'
        detalle = '; '.join(f"{pienso}: {', '.join(silos)}" for pienso, silos in agrupadas.items())
        return (f'Granja {granja}. Máximos en kilos enteros si pides solo ese pienso para ese silo: {detalle}. '
                'El pedido debe sumar al menos 5000 kg. Brain no informa de la ocupación del silo.')

    if estado not in {'PP_INFO_HISTORY', 'PP_INFO_TOP', 'PP_INFO_PREFERENCES'}:
        return 'Puedes consultar granjas, silos, piensos compatibles, historial o ranking de piensos.'
    if historial is None:
        return 'El historial de pedidos no está disponible.'
    referencia_historial = campos.get('Granja') or (referencia if estado == 'PP_INFO_PREFERENCES' else None)
    granja = validador.consultar_granja(referencia_historial) if referencia_historial and not todas else None
    resumen = historial(granja)
    alcance = f' en la granja {granja}' if granja else ''
    if not resumen['total']:
        return f'Aún no hay pedidos registrados{alcance} en el historial de este servidor.'
    if estado == 'PP_INFO_HISTORY':
        detalle = ', '.join(f'{codigo}: {cantidad}' for codigo, cantidad in sorted(resumen['granjas'].items()))
        return f"Pedidos registrados{alcance}: {resumen['total']}. Por granja: {detalle}."
    if todas:
        detalle = '; '.join(
            f"{codigo}: " + ', '.join(f'{pienso} ({cantidad})' for pienso, (cantidad, _) in _ranking(fichas)[:3])
            for codigo, fichas in sorted(resumen['preferencias'].items())
        )
        return f'Piensos más pedidos por granja, con número de pedidos: {detalle}.'
    ranking = _ranking(resumen['piensos'])
    detalle = '; '.join(f"{codigo}: {cantidad} {'pedido' if cantidad == 1 else 'pedidos'}, {kilos:f} kg"
                        for codigo, (cantidad, kilos) in ranking[:5])
    return f'Piensos más pedidos{alcance} según el historial: {detalle}. Ordenados por número de pedidos.'
