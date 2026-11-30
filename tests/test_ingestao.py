import io
import zipfile

import pytest

from pipeline import baixar, carregar


def _zip_com(arquivos: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for nome, conteudo in arquivos.items():
            z.writestr(nome, conteudo)
    return buffer.getvalue()


def test_extrai_o_csv_do_zip(tmp_path):
    destino = baixar.extrair_csv(_zip_com({"Ano-2025.csv": b"a;b\n1;2\n"}), tmp_path / "Ano-2025.csv")
    assert destino.read_bytes() == b"a;b\n1;2\n"


def test_zip_inesperado_falha_com_mensagem_clara(tmp_path):
    with pytest.raises(RuntimeError, match="esperava 1 CSV"):
        baixar.extrair_csv(_zip_com({"a.csv": b"", "b.csv": b""}), tmp_path / "x.csv")


class _Resposta:
    def __init__(self, status, conteudo=b""):
        self.status_code, self.content = status, conteudo

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)


class _Sessao:
    def __init__(self, resposta):
        self.resposta, self.chamadas = resposta, 0

    def get(self, url, timeout=None):
        self.chamadas += 1
        return self.resposta


def test_ano_inexistente_nao_fica_tentando(tmp_path):
    sessao = _Sessao(_Resposta(404))
    with pytest.raises(RuntimeError, match="falha ao baixar"):
        baixar.baixar_ano(1900, tmp_path, sessao)
    assert sessao.chamadas == 1


def test_baixar_ano_salva_csv(tmp_path):
    sessao = _Sessao(_Resposta(200, _zip_com({"Ano-2025.csv": b"x"})))
    assert baixar.baixar_ano(2025, tmp_path, sessao).read_bytes() == b"x"


def test_layout_inesperado_e_detectado(tmp_path):
    arquivo = tmp_path / "Ano-2025.csv"
    arquivo.write_text('"txNomeParlamentar";"vlrLiquido"\n"A";"10.00"\n', encoding="utf-8-sig")
    with pytest.raises(carregar.LayoutInesperado, match="datEmissao"):
        carregar.carregar([arquivo], tmp_path / "banco.duckdb")
