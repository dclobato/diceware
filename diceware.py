import argparse
import math
from collections import defaultdict
from itertools import product
from pathlib import Path


def relatorio_entropia(alvo: int, n_dados: int, max_palavras: int = 5) -> None:
    """
    Exibe a entropia (em bits) de passphrases formadas por 1..max_palavras
    palavras escolhidas independentemente de uma lista de tamanho `alvo`.

    Para passphrases Diceware, a entropia é exata (distribuição uniforme
    conhecida), ao contrário de senhas escolhidas por humanos.

    Referências de segurança adotadas (consenso da comunidade, não limiares
    normativos do NIST SP 800-63B-4 (https://csrc.nist.gov/pubs/sp/800/63/b/4/final),
    que se baseia em comprimento mínimo de 15 caracteres, não em bits):

      < 60 bits: inadequado para uso moderno
       60-80 bits: uso pessoal de baixo risco
       80-100 bits: forte (referência EFF / comunidade Diceware)
      > 100 bits: excelente / resistente a ataques de longo prazo
    """
    bits_por_palavra = math.log2(alvo)  # log2(6^n) = n x log2(6)
    largura_h = 7

    print()
    print("─" * 58)
    print(f"  Entropia da passphrase  (lista com {alvo:,} palavras, {n_dados} dado(s))")
    print("─" * 58)
    print(f"  {'Palavras':>8}  {'Espaço de busca':>22}  {'Entropia':>{largura_h}}  Avaliação")
    print("─" * 58)

    avaliacoes = [
        (128, "excelente *"),
        (100, "muito forte"),
        (80, "forte"),
        (60, "aceitável"),
        (0, "fraco x"),
    ]

    for w in range(1, max_palavras + 1):
        entropia = w * bits_por_palavra
        espaco = alvo**w  # número total de passphrases possíveis

        # notação científica compacta para o espaço de busca
        exp = int(math.log10(espaco))
        base = espaco / (10**exp)
        espaco_str = f"{base:.2f}x10^{exp}"

        avaliacao = next(label for limite, label in avaliacoes if entropia >= limite)

        print(f"  {w:>8}  {espaco_str:>22}  {entropia:>{largura_h}.2f}b  {avaliacao}")

    print("─" * 58)
    print(f"  bits/palavra = log₂({alvo:,}) = {bits_por_palavra:.4f} b")
    print("─" * 58)


def gerar_codigos_diceware(n_dados: int) -> list[str]:
    """Gera os 6^n_dados códigos Diceware (111...1 - 666...6) em ordem."""
    return ["".join(map(str, combo)) for combo in product(range(1, 7), repeat=n_dados)]


def pre_processar(entrada: Path, comprimento_prefixo: int) -> list[str]:
    prefixos_vistos: set[str] = set()
    candidatas: list[str] = []

    with entrada.open(encoding="utf-8") as fin:
        for linha in fin:
            palavra = linha.strip().lower()
            if not palavra:
                continue
            prefixo = palavra[:comprimento_prefixo]
            if prefixo not in prefixos_vistos:
                prefixos_vistos.add(prefixo)
                candidatas.append(palavra)

    return candidatas


def encontrar_prefixo_minimo(
    entrada: Path, alvo: int, prefixo_inicial: int = 4
) -> tuple[int, list[str]]:
    for comprimento in range(prefixo_inicial, 30):
        candidatas = pre_processar(entrada, comprimento)
        print(f"  Prefixo {comprimento}: {len(candidatas):,} candidatas")
        if len(candidatas) > alvo:
            return comprimento, candidatas

    raise RuntimeError(
        "Não foi possível obter candidatas suficientes com nenhum comprimento de prefixo razoável."
    )


def refinar(candidatas: list[str], alvo: int, min_len: int = 6) -> list[str]:
    por_tamanho: dict[int, list[str]] = defaultdict(list)
    for p in candidatas:
        if len(p) >= min_len:
            por_tamanho[len(p)].append(p)

    for tamanho in por_tamanho:
        por_tamanho[tamanho].sort()

    total = sum(len(g) for g in por_tamanho.values())

    if total <= alvo:
        resultado = [p for g in por_tamanho.values() for p in g]
        resultado.sort()
        return resultado

    tamanhos_asc = sorted(por_tamanho.keys())
    resultado: list[str] = []

    for tamanho in tamanhos_asc:
        grupo = por_tamanho[tamanho]
        restante_sem_grupo = total - len(grupo)

        if restante_sem_grupo >= alvo:
            total = restante_sem_grupo
        else:
            manter = alvo - restante_sem_grupo
            resultado = grupo[:manter]
            for t in tamanhos_asc:
                if t > tamanho:
                    resultado.extend(por_tamanho[t])
            break

    resultado.sort()
    return resultado


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera uma wordlist Diceware em português a partir de um dicionário.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "entrada",
        type=Path,
        help="Arquivo de entrada (uma palavra por linha, ordenado).",
    )
    parser.add_argument("saida", type=Path, help="Arquivo de saída no formato Diceware.")
    parser.add_argument(
        "-d",
        "--dados",
        type=int,
        default=5,
        metavar="N",
        help="Número de dados. O alvo será 6^N palavras.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    entrada: Path = args.entrada
    saida: Path = args.saida
    n_dados: int = args.dados
    alvo: int = 6**n_dados

    if not entrada.is_file():
        print(f"Erro: arquivo '{entrada}' não encontrado.")
        raise SystemExit(1)

    print(f"Configuração: {n_dados} dado(s) → alvo de {alvo:,} palavras (6^{n_dados}).\n")

    print(f"Buscando comprimento de prefixo mínimo para superar {alvo:,} candidatas...")
    comprimento_usado, candidatas = encontrar_prefixo_minimo(entrada, alvo)
    print(f"  → Usando prefixo de {comprimento_usado} letras ({len(candidatas):,} candidatas).\n")

    print("Refinando por comprimento mínimo...")
    resultado = refinar(candidatas, alvo=alvo, min_len=6)

    dist: dict[int, int] = defaultdict(int)
    for p in resultado:
        dist[len(p)] += 1
    print(f"  → Comprimento mínimo final: {min(dist)} letras")
    print(f"  → Distribuição: { {k: dist[k] for k in sorted(dist)} }")

    codigos = gerar_codigos_diceware(n_dados)
    assert len(codigos) == alvo == len(resultado), "ERRO: contagem inconsistente!"

    with saida.open("w", encoding="utf-8") as fout:
        for codigo, palavra in zip(codigos, resultado):
            fout.write(f"{codigo}\t{palavra}\n")

    print(f"\nConcluído. Palavras escritas: {len(resultado):,} → '{saida}'")
    print("Exemplo das primeiras entradas:")
    for codigo, palavra in zip(codigos[:5], resultado[:5]):
        print(f"  {codigo}\t{palavra}")

    relatorio_entropia(alvo, n_dados)


if __name__ == "__main__":
    main()
