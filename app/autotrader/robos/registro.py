"""Registro dos robos do cliente.

Um robo e: uma estrategia (congelada), uma conta, um magic proprio, um valor alocado e um interruptor.

Regras que o registro garante:
 - a estrategia de um robo nunca muda depois de criado. Quem quer mudar cria outro robo.
 - cada robo tem magic unico na maquina, para dois robos nunca mexerem na posicao um do outro.
 - o robo guarda a versao do executor com que nasceu, e so troca quando o cliente pedir.
 - mandar um robo da demo para a real cria um robo NOVO, que comeca do zero, com seu proprio valor
   alocado. O original continua na demo, intacto.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..caminhos import arquivo_robos, pasta_estrategias
from ..mt5 import ponte

MAGIC_BASE = 7700000          # faixa dos nossos robos; 0 nunca e usado
MAGIC_TETO = 7799999
VERSAO_EXECUTOR_ATUAL = "1"
MAX_ROBOS_POR_ESCRITORIO = 10
NOME_OK = re.compile(r"^[^\x00-\x1f]{1,40}$")


class ErroRegistro(Exception):
    """Erro que o cliente precisa ler em portugues claro."""


@dataclass
class Robo:
    id: str
    nome: str
    conta_login: int
    conta_servidor: str
    demo: bool
    magic: int
    valor_alocado: float
    arquivo_estrategia: str
    estrategia_nome: str
    ativo: str
    timeframe: str
    versao_executor: str = VERSAO_EXECUTOR_ATUAL
    ligado: bool = False
    fechar_ao_desligar: bool = False
    criado_em: int = field(default_factory=lambda: int(time.time()))
    origem_robo_id: str | None = None     # preenchido quando veio da demo para a real
    posicao_escritorio: int = 0

    @property
    def conta_chave(self) -> str:
        return f"{self.conta_login}@{self.conta_servidor}"

    def como_dict(self) -> dict:
        d = asdict(self)
        d["conta_chave"] = self.conta_chave
        return d


class Registro:
    def __init__(self, caminho: Path | None = None):
        self.caminho = caminho or arquivo_robos()
        self._robos: dict[str, Robo] = {}
        self.carregar()

    # ---------- disco ----------

    def carregar(self) -> None:
        self._robos = {}
        if not self.caminho.exists():
            return
        try:
            dados = json.loads(self.caminho.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        for d in dados.get("robos", []):
            try:
                self._robos[d["id"]] = Robo(**{k: v for k, v in d.items() if k != "conta_chave"})
            except TypeError:
                continue      # robo gravado por uma versao que nao conhecemos: ignora, nao apaga

    def salvar(self) -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        dados = {"versao": 1, "robos": [r.como_dict() for r in self._robos.values()]}
        fd, tmp = tempfile.mkstemp(dir=str(self.caminho.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                json.dump(dados, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.caminho)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    # ---------- consulta ----------

    def todos(self) -> list[Robo]:
        return sorted(self._robos.values(), key=lambda r: (r.criado_em, r.id))

    def ids(self) -> list[str]:
        return list(self._robos)

    def pegar(self, robo_id: str) -> Robo:
        if robo_id not in self._robos:
            raise ErroRegistro("esse robo nao existe mais.")
        return self._robos[robo_id]

    def da_conta(self, conta_chave: str) -> list[Robo]:
        return [r for r in self.todos() if r.conta_chave == conta_chave]

    def do_tipo(self, demo: bool) -> list[Robo]:
        return [r for r in self.todos() if r.demo == demo]

    # ---------- criacao ----------

    def _proximo_magic(self) -> int:
        usados = {r.magic for r in self._robos.values()}
        for m in range(MAGIC_BASE + 1, MAGIC_TETO + 1):
            if m not in usados:
                return m
        raise ErroRegistro("acabaram os numeros de robo nesta maquina.")

    def _proxima_posicao(self, conta_chave: str) -> int:
        ocupadas = {r.posicao_escritorio for r in self.da_conta(conta_chave)}
        for p in range(MAX_ROBOS_POR_ESCRITORIO):
            if p not in ocupadas:
                return p
        return len(ocupadas)        # escritorio cheio: o painel mostra em outra prateleira

    def criar(self, *, nome: str, estrategia: dict, conta_login: int, conta_servidor: str,
              demo: bool, valor_alocado: float, saldo_disponivel: float | None = None,
              origem_robo_id: str | None = None) -> Robo:
        """Cria o robo, congela a estrategia e grava os arquivos que o executor le."""
        nome = (nome or "").strip()
        if not NOME_OK.match(nome):
            raise ErroRegistro("de um nome ao robo, de 1 a 40 caracteres.")
        if any(r.nome.lower() == nome.lower() and r.conta_chave == f"{conta_login}@{conta_servidor}"
               for r in self._robos.values()):
            raise ErroRegistro(f"ja existe um robo chamado '{nome}' nesta conta.")
        valor = round(float(valor_alocado), 2)
        if valor <= 0:
            raise ErroRegistro("o valor alocado ao robo tem que ser maior que zero.")
        if saldo_disponivel is not None and valor > round(float(saldo_disponivel), 2):
            raise ErroRegistro(
                f"o valor alocado ({valor:.2f}) passa do saldo disponivel da conta "
                f"({float(saldo_disponivel):.2f}).")

        from ..schema import validar          # import tardio para o registro nao depender do schema
        r = validar(estrategia)
        if not r.ok:
            raise ErroRegistro("a estrategia nao passou na validacao:\n" + r.texto())

        robo_id = "r_" + uuid.uuid4().hex[:12]
        conta_chave = f"{conta_login}@{conta_servidor}"
        arq = pasta_estrategias() / f"{robo_id}.json"
        arq.write_text(json.dumps(estrategia, ensure_ascii=False, indent=1), encoding="utf-8")

        robo = Robo(
            id=robo_id, nome=nome, conta_login=int(conta_login), conta_servidor=str(conta_servidor),
            demo=bool(demo), magic=self._proximo_magic(), valor_alocado=valor,
            arquivo_estrategia=str(arq), estrategia_nome=str(estrategia.get("nome") or nome),
            ativo=str(estrategia["ativo"]), timeframe=str(estrategia["timeframe"]),
            versao_executor=VERSAO_EXECUTOR_ATUAL, ligado=False,
            origem_robo_id=origem_robo_id, posicao_escritorio=self._proxima_posicao(conta_chave),
        )
        self._robos[robo_id] = robo
        self.salvar()
        ponte.gravar_estrategia(robo_id, estrategia)
        self._sincronizar(robo)
        return robo

    def enviar_para_real(self, robo_id: str, *, conta_login: int, conta_servidor: str,
                         valor_alocado: float, saldo_disponivel: float | None = None,
                         nome: str | None = None) -> Robo:
        """Cria um robo novo na conta real com a MESMA estrategia. O da demo continua intacto."""
        origem = self.pegar(robo_id)
        if not origem.demo:
            raise ErroRegistro("esse robo ja esta numa conta real.")
        estrategia = json.loads(Path(origem.arquivo_estrategia).read_text(encoding="utf-8"))
        return self.criar(nome=(nome or origem.nome), estrategia=estrategia, conta_login=conta_login,
                          conta_servidor=conta_servidor, demo=False, valor_alocado=valor_alocado,
                          saldo_disponivel=saldo_disponivel, origem_robo_id=origem.id)

    # ---------- mudancas permitidas ----------

    def ligar(self, robo_id: str, ligado: bool, fechar_ao_desligar: bool | None = None) -> Robo:
        robo = self.pegar(robo_id)
        robo.ligado = bool(ligado)
        if fechar_ao_desligar is not None:
            robo.fechar_ao_desligar = bool(fechar_ao_desligar)
        self.salvar()
        self._sincronizar(robo)
        return robo

    def realocar(self, robo_id: str, valor_alocado: float,
                 saldo_disponivel: float | None = None) -> Robo:
        robo = self.pegar(robo_id)
        valor = round(float(valor_alocado), 2)
        if valor <= 0:
            raise ErroRegistro("o valor alocado ao robo tem que ser maior que zero.")
        if saldo_disponivel is not None and valor > round(float(saldo_disponivel), 2):
            raise ErroRegistro(f"o valor alocado ({valor:.2f}) passa do saldo disponivel da conta "
                               f"({float(saldo_disponivel):.2f}).")
        robo.valor_alocado = valor
        self.salvar()
        self._sincronizar(robo)
        return robo

    def renomear(self, robo_id: str, nome: str) -> Robo:
        robo = self.pegar(robo_id)
        nome = (nome or "").strip()
        if not NOME_OK.match(nome):
            raise ErroRegistro("de um nome ao robo, de 1 a 40 caracteres.")
        robo.nome = nome
        self.salvar()
        return robo

    def trocar_versao_executor(self, robo_id: str, versao: str) -> Robo:
        """So o cliente pede isso, robo por robo. Atualizacao nenhuma faz isso sozinha."""
        robo = self.pegar(robo_id)
        robo.versao_executor = str(versao)
        self.salvar()
        self._sincronizar(robo)
        return robo

    def apagar(self, robo_id: str) -> None:
        robo = self.pegar(robo_id)
        if robo.ligado:
            raise ErroRegistro("desligue o robo antes de apagar.")
        del self._robos[robo_id]
        self.salvar()
        ponte.apagar_robo(robo_id)
        # a estrategia em %APPDATA% fica: e o trabalho do cliente

    # ---------- arquivos que o executor le ----------

    def _sincronizar(self, robo: Robo) -> None:
        ponte.gravar_config(robo.id, magic=robo.magic, valor_alocado=robo.valor_alocado,
                            ligado=robo.ligado, fechar_ao_desligar=robo.fechar_ao_desligar,
                            versao_executor=robo.versao_executor)

    def sincronizar_todos(self) -> None:
        for robo in self._robos.values():
            if ponte.ler_estrategia(robo.id) is None:
                try:
                    est = json.loads(Path(robo.arquivo_estrategia).read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                ponte.gravar_estrategia(robo.id, est)
            self._sincronizar(robo)


REGISTRO = Registro()
