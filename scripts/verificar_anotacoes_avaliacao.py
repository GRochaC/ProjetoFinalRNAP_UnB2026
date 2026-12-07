"""Valida fichas de validação/teste contra as partições fixas, sem classificá-las."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from scripts.verificar_anotacoes_treinamento import CRITERIOS


RAIZ = Path(__file__).resolve().parents[1]
HASHES = {
    "validacao": "a10a60e714745b9ca05a1386fca9d7bd700f64c507d6a099c949cf80f9f02254",
    "teste": "650bbddd46eabca92b4cfb47ed57f0db1a20b217c7dd893f86a5a028bfff8ae3",
}


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ler(p):
    linhas = p.read_text(encoding="utf-8").splitlines()
    assert all(linhas), f"Linha vazia: {p}"
    return [json.loads(linha) for linha in linhas]


def verificar_particao(nome):
    origem = RAIZ / "data/particoes" / f"{nome}.jsonl"
    destino = RAIZ / "data/anotacoes" / nome / "anotacoes.jsonl"
    fonte, fichas = ler(origem), ler(destino)
    assert sha256(origem) == HASHES[nome], f"Partição alterada: {nome}"
    assert len(fonte) == len(fichas) == 200
    assert len({(type(x['id']).__name__, x['id']) for x in fonte}) == 200
    assert len({(type(x['id_exemplo']).__name__, x['id_exemplo']) for x in fichas}) == 200
    for src, x in zip(fonte, fichas):
        ctx = f"{nome}, ID {src['id']}"
        assert type(src['id']) is type(x['id_exemplo']) and src['id'] == x['id_exemplo'], ctx
        assert src['nome_servico'] == x['titulo'] and src['o_que_e'] == x['definicao'], ctx
        assert x['titulo'].strip() and x['definicao'].strip(), ctx
        assert x['anotador'] == 'agente_ia' and x['versao_manual'] == '0.2', ctx
        assert x['tempo_segundos'] is None, ctx
        assert set(x['rotulos']) == set(x['evidencias']) == set(CRITERIOS), ctx
        assert isinstance(x['duvidas'], list), ctx
        bloqueios = []
        for d in x['duvidas']:
            assert set(d) == {'criterio', 'trecho', 'questao', 'impede_conclusao',
                              'decisao', 'responsavel_decisao', 'fonte'}, ctx
            assert d['criterio'] in (*CRITERIOS, 'extracao'), ctx
            assert type(d['impede_conclusao']) is bool, ctx
            assert isinstance(d['trecho'], str) and d['trecho'], ctx
            assert d['trecho'] in x['titulo'] or d['trecho'] in x['definicao'], ctx
            assert isinstance(d['questao'], str) and d['questao'].strip(), ctx
            if d['decisao'] is not None:
                assert isinstance(d['decisao'], str) and d['decisao'].strip(), ctx
                assert d['responsavel_decisao'], ctx
            if d['impede_conclusao'] and d['decisao'] is None:
                bloqueios.append(d['criterio'])
        for k in CRITERIOS:
            r, evidencias = x['rotulos'][k], x['evidencias'][k]
            assert r is None or (type(r) is int and r in (0, 1)), ctx
            assert isinstance(evidencias, list), ctx
            assert bool(evidencias) == (r == 1), (ctx, k)
            if r is None:
                assert k in bloqueios or 'extracao' in bloqueios, (ctx, k)
            if k in bloqueios:
                assert r is None, (ctx, k)
            for e in evidencias:
                assert isinstance(e['trecho'], str) and e['trecho'], ctx
                assert e['trecho'] in x['titulo'] or e['trecho'] in x['definicao'], (ctx, k, e)
                assert isinstance(e['justificativa'], str) and e['justificativa'].strip(), ctx
                if k == 'inversao_ordem_direta':
                    assert isinstance(e['ordem_direta'], str) and e['ordem_direta'].strip(), ctx
        pendente = bool(bloqueios) or any(r is None for r in x['rotulos'].values())
        assert x['status'] == ('pendente_revisao' if pendente else 'concluida'), ctx
    return {
        'origem': str(origem.relative_to(RAIZ)), 'entrada_sha256': sha256(origem),
        'saida': str(destino.relative_to(RAIZ)), 'saida_sha256': sha256(destino),
        'quantidade_examinada': len(fichas),
        'status': dict(Counter(x['status'] for x in fichas)),
        'rotulos': {k: {'positivos': sum(x['rotulos'][k] == 1 for x in fichas),
                       'negativos': sum(x['rotulos'][k] == 0 for x in fichas),
                       'nulos': sum(x['rotulos'][k] is None for x in fichas)} for k in CRITERIOS},
        'ids_pendentes': [x['id_exemplo'] for x in fichas if x['status'] == 'pendente_revisao'],
        'duvidas': {
            'total': sum(len(x['duvidas']) for x in fichas),
            'resolvidas': sum(d['decisao'] is not None for x in fichas for d in x['duvidas']),
            'abertas_impeditivas': sum(d['impede_conclusao'] and d['decisao'] is None for x in fichas for d in x['duvidas']),
            'abertas_nao_impeditivas': sum(not d['impede_conclusao'] and d['decisao'] is None for x in fichas for d in x['duvidas']),
        },
    }


def verificar():
    resultados = {n: verificar_particao(n) for n in HASHES}
    particoes = {n: ler(RAIZ / 'data/particoes' / f'{n}.jsonl')
                 for n in ('candidatos', 'validacao', 'teste')}
    for a, b in (('candidatos', 'validacao'), ('candidatos', 'teste'), ('validacao', 'teste')):
        for campo in ('id', 'url'):
            assert not ({x[campo] for x in particoes[a]} & {x[campo] for x in particoes[b]}), (a, b, campo)
        textos = lambda n: {(' '.join(x['nome_servico'].split()), ' '.join(x['o_que_e'].split()))
                            for x in particoes[n]}
        assert not (textos(a) & textos(b)), (a, b, 'texto duplicado')
    return {'particoes_disjuntas_por_id_url_texto_exato_normalizado': True, **resultados}


if __name__ == '__main__':
    print(json.dumps(verificar(), ensure_ascii=False, indent=2))
