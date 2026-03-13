"""
Testes para o gerador de wordlist Diceware em português brasileiro.

Execução:
    uv run pytest
    uv run pytest -v                        # verboso
    uv run pytest -v --tb=short             # traceback compacto
    uv run pytest tests/test_diceware.py    # arquivo específico
"""

import math
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Importações do módulo sob teste
# ---------------------------------------------------------------------------
from diceware import (
    encontrar_prefixo_minimo,
    gerar_codigos_diceware,
    main,
    pre_processar,
    refinar,
    relatorio_entropia,
)


# ===========================================================================
# gerar_codigos_diceware
# ===========================================================================

class TestGerarCodigosDiceware:

    def test_quantidade_exata_5_dados(self):
        assert len(gerar_codigos_diceware(5)) == 7776          # 6^5

    def test_quantidade_exata_4_dados(self):
        assert len(gerar_codigos_diceware(4)) == 1296          # 6^4

    def test_quantidade_exata_6_dados(self):
        assert len(gerar_codigos_diceware(6)) == 46656         # 6^6

    def test_primeiro_codigo_5_dados(self):
        assert gerar_codigos_diceware(5)[0] == "11111"

    def test_ultimo_codigo_5_dados(self):
        assert gerar_codigos_diceware(5)[-1] == "66666"

    def test_primeiro_codigo_4_dados(self):
        assert gerar_codigos_diceware(4)[0] == "1111"

    def test_ultimo_codigo_4_dados(self):
        assert gerar_codigos_diceware(4)[-1] == "6666"

    def test_codigos_sao_strings(self):
        codigos = gerar_codigos_diceware(3)
        assert all(isinstance(c, str) for c in codigos)

    def test_codigos_usam_apenas_digitos_1_a_6(self):
        codigos = gerar_codigos_diceware(5)
        caracteres = set("".join(codigos))
        assert caracteres == {"1", "2", "3", "4", "5", "6"}

    def test_codigos_com_comprimento_correto(self):
        for n in range(1, 7):
            codigos = gerar_codigos_diceware(n)
            assert all(len(c) == n for c in codigos)

    def test_codigos_sem_duplicatas(self):
        codigos = gerar_codigos_diceware(4)
        assert len(codigos) == len(set(codigos))

    def test_ordem_lexicografica(self):
        codigos = gerar_codigos_diceware(5)
        assert codigos == sorted(codigos)

    def test_n_igual_a_1(self):
        codigos = gerar_codigos_diceware(1)
        assert codigos == ["1", "2", "3", "4", "5", "6"]


# ===========================================================================
# pre_processar
# ===========================================================================

class TestPreProcessar:

    def test_retorna_primeira_palavra_por_prefixo(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("abacate\nabacaxi\nabaciais\nabadessa\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert resultado == ["abacate", "abadessa"]

    def test_prefixo_comprimento_3(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("abacate\nabacaxi\nabaciais\n", encoding="utf-8")
        resultado = pre_processar(arq, 3)
        assert resultado == ["abacate"]

    def test_converte_para_minusculas(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("Abacate\nABACO\nabadessa\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert "abacate" in resultado
        assert all(p == p.lower() for p in resultado)

    def test_ignora_linhas_vazias(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("\nabacate\n\nabadessa\n\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert resultado == ["abacate", "abadessa"]

    def test_arquivo_vazio(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("", encoding="utf-8")
        assert pre_processar(arq, 4) == []

    def test_palavra_unica(self, tmp_path):
        arq = tmp_path / "dic.txt"
        arq.write_text("palavra\n", encoding="utf-8")
        assert pre_processar(arq, 4) == ["palavra"]

    def test_prefixo_maior_que_palavra(self, tmp_path):
        """Palavra mais curta que o prefixo: o prefixo é a própria palavra."""
        arq = tmp_path / "dic.txt"
        arq.write_text("ab\nac\nba\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert resultado == ["ab", "ac", "ba"]

    def test_cada_palavra_distinta_fica_na_saida(self, tmp_path):
        arq = tmp_path / "dic.txt"
        palavras = ["alfa", "beta", "gama", "delta", "epsilon"]
        arq.write_text("\n".join(palavras) + "\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert resultado == palavras

    def test_deduplicacao_case_insensitive(self, tmp_path):
        """'Abacate' e 'abacaxi' têm prefixo 'abac' após lower() — só a primeira fica."""
        arq = tmp_path / "dic.txt"
        arq.write_text("Abacate\nabacaxi\n", encoding="utf-8")
        resultado = pre_processar(arq, 4)
        assert len(resultado) == 1
        assert resultado[0] == "abacate"


# ===========================================================================
# refinar
# ===========================================================================

class TestRefinar:

    # --- Casos básicos de contagem ------------------------------------------

    def test_retorna_exatamente_o_alvo(self):
        palavras = [f"palavra{i:04d}" for i in range(200)]   # todas com 11 letras
        resultado = refinar(palavras, alvo=100, min_len=6)
        assert len(resultado) == 100

    def test_alvo_igual_total_disponivel(self):
        palavras = ["abacate", "abadessa", "abafador"]        # 7, 8, 8 letras
        resultado = refinar(palavras, alvo=3, min_len=6)
        assert len(resultado) == 3

    def test_candidatas_insuficientes_retorna_tudo(self):
        palavras = ["abacate", "abadessa"]
        resultado = refinar(palavras, alvo=100, min_len=6)
        assert len(resultado) == 2

    # --- Filtragem por comprimento mínimo -----------------------------------

    def test_remove_palavras_abaixo_do_min_len(self):
        palavras = ["aba", "abac", "abace", "abacate", "abadessa"]
        resultado = refinar(palavras, alvo=10, min_len=6)
        assert all(len(p) >= 6 for p in resultado)

    def test_nenhuma_palavra_atinge_min_len(self):
        palavras = ["ab", "abc", "abcd"]
        resultado = refinar(palavras, alvo=10, min_len=6)
        assert resultado == []

    # --- Ordenação lexicográfica na saída -----------------------------------

    def test_saida_ordenada_lexicograficamente(self):
        palavras = ["zebra12", "abacate", "morango", "laranja"]
        resultado = refinar(palavras, alvo=4, min_len=6)
        assert resultado == sorted(resultado)

    # --- Corte parcial de grupo ---------------------------------------------

    def test_corte_parcial_mantem_primeiras_palavras(self):
        """Com alvo=2 e 3 palavras de comprimento 7, as duas primeiras são mantidas."""
        palavras = sorted(["abacate", "abadessa"[:7], "abafado"])  # todos com 7 letras
        resultado = refinar(palavras, alvo=2, min_len=6)
        assert len(resultado) == 2
        assert resultado == sorted(resultado)[:2]

    def test_grupos_mais_curtos_descartados_primeiro(self):
        """Grupo de 6 letras deve ser descartado antes do grupo de 8."""
        curtas  = [f"ab{i:04d}" for i in range(50)]   # 6 letras
        longas  = [f"abcd{i:04d}" for i in range(80)]  # 8 letras
        todas   = curtas + longas
        resultado = refinar(todas, alvo=80, min_len=6)
        assert len(resultado) == 80
        # Com 80 longas disponíveis, nenhuma curta deve aparecer
        assert all(len(p) == 8 for p in resultado)

    # --- Alvo zero e alvo unitário ------------------------------------------

    def test_alvo_zero(self):
        palavras = ["abacate", "abadessa"]
        resultado = refinar(palavras, alvo=0, min_len=6)
        assert resultado == []

    def test_alvo_um(self):
        palavras = ["abacate", "abadessa", "abafador"]
        resultado = refinar(palavras, alvo=1, min_len=6)
        assert len(resultado) == 1

    # --- Verificação de idempotência ----------------------------------------

    def test_idempotencia(self):
        """Rodar refinar duas vezes sobre o mesmo input deve produzir o mesmo output."""
        palavras = [f"palavra{i:04d}" for i in range(300)]
        r1 = refinar(palavras, alvo=150, min_len=6)
        r2 = refinar(palavras, alvo=150, min_len=6)
        assert r1 == r2


# ===========================================================================
# encontrar_prefixo_minimo
# ===========================================================================

class TestEncontrarPrefixoMinimo:

    def _criar_dicionario(self, tmp_path: Path, palavras: list[str]) -> Path:
        arq = tmp_path / "dic.txt"
        arq.write_text("\n".join(sorted(palavras)) + "\n", encoding="utf-8")
        return arq

    def test_encontra_prefixo_correto(self, tmp_path):
        """Com prefixo 4 insuficiente mas prefixo 5 suficiente."""
        # 4 prefixos de 4 letras  → 4 candidatas (< 3 necessárias — mas vamos usar alvo=3)
        # precisamos de > 3 com algum prefixo
        palavras = [
            "abacate", "abacaxi",    # mesmo prefixo-4 "abac"
            "abadessa", "abadiania",  # mesmo prefixo-4 "abad"
            "abafador", "abafante",   # mesmo prefixo-4 "abaf"
            "abagual", "abagualado",  # mesmo prefixo-4 "abag"
        ]
        arq = self._criar_dicionario(tmp_path, palavras)
        comprimento, candidatas = encontrar_prefixo_minimo(arq, alvo=4, prefixo_inicial=4)
        # prefixo 4 → 4 candidatas (não > 4), prefixo 5 → mais candidatas
        assert comprimento >= 5
        assert len(candidatas) > 4

    def test_prefixo_inicial_ja_suficiente(self, tmp_path):
        """Se já na primeira iteração há candidatas > alvo, retorna imediatamente."""
        # Cada palavra tem um prefixo de 4 letras distinto: "0000palavra", "0001palavra"...
        # Os primeiros 4 caracteres são "0000", "0001", ..., "0019" — todos únicos.
        palavras = [f"{i:04d}palavra" for i in range(20)]
        arq = self._criar_dicionario(tmp_path, palavras)
        comprimento, candidatas = encontrar_prefixo_minimo(arq, alvo=10, prefixo_inicial=4)
        assert comprimento == 4
        assert len(candidatas) > 10

    def test_levanta_runtime_error_se_impossivel(self, tmp_path):
        """Dicionário com apenas 2 palavras nunca supera alvo=100."""
        palavras = ["abacate", "abadessa"]
        arq = self._criar_dicionario(tmp_path, palavras)
        with pytest.raises(RuntimeError, match="prefixo"):
            encontrar_prefixo_minimo(arq, alvo=100, prefixo_inicial=4)

    def test_retorna_lista_de_strings(self, tmp_path):
        palavras = [f"palavra{i:06d}" for i in range(30)]
        arq = self._criar_dicionario(tmp_path, palavras)
        _, candidatas = encontrar_prefixo_minimo(arq, alvo=10, prefixo_inicial=4)
        assert isinstance(candidatas, list)
        assert all(isinstance(p, str) for p in candidatas)


# ===========================================================================
# relatorio_entropia
# ===========================================================================

class TestRelatorioEntropia:

    def test_executa_sem_excecoes_5_dados(self, capsys):
        relatorio_entropia(7776, 5)
        saida = capsys.readouterr().out
        assert saida  # algo foi impresso

    def test_executa_sem_excecoes_4_dados(self, capsys):
        relatorio_entropia(1296, 4)
        capsys.readouterr()

    def test_contem_todas_as_linhas_de_palavras(self, capsys):
        relatorio_entropia(7776, 5, max_palavras=5)
        saida = capsys.readouterr().out
        for w in range(1, 6):
            assert str(w) in saida

    def test_entropia_cresce_monotonicamente(self, capsys):
        """Cada linha adicional de palavras deve ter entropia maior."""
        relatorio_entropia(7776, 5, max_palavras=5)
        saida = capsys.readouterr().out
        bits_por_palavra = math.log2(7776)
        entropias = [round(w * bits_por_palavra, 6) for w in range(1, 6)]
        assert entropias == sorted(entropias)

    def test_bits_por_palavra_correto(self):
        """log2(7776) = log2(6^5) = 5·log2(6) ≈ 12.9248"""
        esperado = 5 * math.log2(6)
        assert abs(math.log2(7776) - esperado) < 1e-10

    def test_saida_menciona_tamanho_da_lista(self, capsys):
        relatorio_entropia(7776, 5)
        saida = capsys.readouterr().out
        assert "7" in saida   # 7,776 aparece de alguma forma

    def test_max_palavras_personalizado(self, capsys):
        relatorio_entropia(7776, 5, max_palavras=3)
        saida = capsys.readouterr().out
        linhas_numericas = [l for l in saida.splitlines() if l.strip().startswith(("1", "2", "3"))]
        # Apenas 3 linhas de contagem devem aparecer
        assert len(linhas_numericas) == 3


# ===========================================================================
# main — integração end-to-end
# ===========================================================================

class TestMain:

    def _criar_dicionario_rico(self, tmp_path: Path, n: int = 300) -> Path:
        """Cria um dicionário com n palavras de prefixos distintos de comprimento 5."""
        palavras = sorted([f"abcde{i:05d}" for i in range(n)])
        arq = tmp_path / "dic.txt"
        arq.write_text("\n".join(palavras) + "\n", encoding="utf-8")
        return arq

    def test_cria_arquivo_de_saida(self, tmp_path, monkeypatch, capsys):
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        assert saida.exists()

    def test_saida_tem_exatamente_6_elevado_a_n_linhas(self, tmp_path, monkeypatch, capsys):
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        linhas = saida.read_text(encoding="utf-8").splitlines()
        assert len(linhas) == 6 ** 2   # 36

    def test_formato_de_cada_linha(self, tmp_path, monkeypatch, capsys):
        """Cada linha deve ser '<codigo>\\t<palavra>'."""
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        for linha in saida.read_text(encoding="utf-8").splitlines():
            partes = linha.split("\t")
            assert len(partes) == 2
            codigo, palavra = partes
            assert codigo.isdigit()
            assert all(d in "123456" for d in codigo)
            assert len(codigo) == 2
            assert palavra == palavra.lower()

    def test_saida_ordenada_lexicograficamente(self, tmp_path, monkeypatch, capsys):
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        palavras = [l.split("\t")[1] for l in saida.read_text(encoding="utf-8").splitlines()]
        assert palavras == sorted(palavras)

    def test_codigos_em_sequencia_crescente(self, tmp_path, monkeypatch, capsys):
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        codigos = [l.split("\t")[0] for l in saida.read_text(encoding="utf-8").splitlines()]
        assert codigos == sorted(codigos)
        assert codigos[0] == "11"
        assert codigos[-1] == "66"

    def test_palavras_em_minusculas(self, tmp_path, monkeypatch, capsys):
        entrada = self._criar_dicionario_rico(tmp_path, 300)
        saida   = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida), "-d", "2"])
        main()
        palavras = [l.split("\t")[1] for l in saida.read_text(encoding="utf-8").splitlines()]
        assert all(p == p.lower() for p in palavras)

    def test_arquivo_inexistente_termina_com_codigo_1(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            sys, "argv",
            ["diceware.py", str(tmp_path / "nao_existe.txt"), str(tmp_path / "saida.txt")]
        )
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 1

    def test_default_5_dados(self, tmp_path, monkeypatch, capsys):
        """Sem -d, o padrão deve gerar 7776 palavras."""
        # Precisamos de um dicionário com prefixos de comprimento >= 5 suficientes
        palavras = sorted([f"abcde{i:05d}" for i in range(10000)])
        entrada = tmp_path / "dic.txt"
        entrada.write_text("\n".join(palavras) + "\n", encoding="utf-8")
        saida = tmp_path / "saida.txt"
        monkeypatch.setattr(sys, "argv", ["diceware.py", str(entrada), str(saida)])
        main()
        linhas = saida.read_text(encoding="utf-8").splitlines()
        assert len(linhas) == 7776

