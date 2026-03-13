import html
import re
from typing import List
from urllib.parse import unquote

import requests


class WikipediaRegexScraper:
    """Web scraper da Wikipédia usando expressões regulares."""

    URL_REGEX = re.compile(
        r"^https?://pt\.wikipedia\.org/wiki/[A-Za-z0-9_%()\-.,~!$&'*/=+:;áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ\u00C0-\u017F]+(?:#[^\s]*)?$",
        re.IGNORECASE,
    )

    def __init__(self, url: str):
        self.url = url.strip()
        self.html = ""

    @classmethod
    def validar_url(cls, url: str) -> bool:
        return bool(cls.URL_REGEX.fullmatch(url.strip()))

    def baixar_pagina(self) -> None:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
            )
        }

        resposta = requests.get(self.url, headers=headers, timeout=20)
        resposta.raise_for_status()
        self.html = resposta.text

    @staticmethod
    def _limpar_html(texto: str) -> str:
        texto = re.sub(r"<[^>]+>", " ", texto)
        texto = html.unescape(texto)
        texto = re.sub(r"\[[0-9]+\]", " ", texto)
        texto = re.sub(r"\s+", " ", texto)
        return texto.strip()

    def obter_titulo(self) -> str:
        padrao = re.compile(
            r'<h1[^>]*id="firstHeading"[^>]*>(.*?)</h1>',
            re.IGNORECASE | re.DOTALL,
        )

        encontrado = padrao.search(self.html)

        if encontrado:
            return self._limpar_html(encontrado.group(1))

        return ""

    def _extrair_bloco_conteudo(self) -> str:
        padrao = re.compile(
            r'(<div[^>]*id="mw-content-text"[^>]*>.*?)(?:<div[^>]*id="catlinks"|<footer|</body>)',
            re.IGNORECASE | re.DOTALL,
        )

        encontrado = padrao.search(self.html)

        if encontrado:
            return encontrado.group(1)

        return self.html

    def obter_primeiro_paragrafo(self) -> str:

        conteudo = self._extrair_bloco_conteudo()

        padrao = re.compile(
            r'<p[^>]*>(.*?)</p>',
            re.IGNORECASE | re.DOTALL,
        )

        for paragrafo_html in padrao.findall(conteudo):

            texto = self._limpar_html(paragrafo_html)

            if texto and len(texto) > 40:
                return texto

        return ""

    def listar_topicos_indice(self) -> List[str]:

        conteudo = self._extrair_bloco_conteudo()

        padrao = re.compile(
            r'<h([2-6])[^>]*>(.*?)</h\1>',
            re.IGNORECASE | re.DOTALL,
        )

        topicos = []
        vistos = set()

        for _, bloco_html in padrao.findall(conteudo):

            texto = self._limpar_html(bloco_html)

            if texto and texto.lower() not in vistos:
                vistos.add(texto.lower())
                topicos.append(texto)

        return topicos

    def listar_imagens(self) -> List[str]:

        extensoes = r'(?:svg|png|jpe?g|gif|webp)'

        padrao = re.compile(
            rf'/([^/"\s>]+?\.{extensoes})',
            re.IGNORECASE,
        )

        imagens = []
        vistos = set()

        for nome in padrao.findall(self.html):

            nome_limpo = html.unescape(unquote(nome)).strip()

            if nome_limpo and nome_limpo.lower() not in vistos:

                vistos.add(nome_limpo.lower())
                imagens.append(nome_limpo)

        return imagens

    def listar_links_artigos(self) -> List[str]:

        conteudo = self._extrair_bloco_conteudo()

        padrao = re.compile(
            r'href="/wiki/([^"#?:]+)"',
            re.IGNORECASE,
        )

        links = []
        vistos = set()

        for destino in padrao.findall(conteudo):

            destino = html.unescape(unquote(destino)).strip()

            if not destino or ":" in destino:
                continue

            url = f"https://pt.wikipedia.org/wiki/{destino}"

            if url.lower() not in vistos:

                vistos.add(url.lower())
                links.append(url)

        return links

    def listar_categorias(self) -> List[str]:

        padrao = re.compile(
            r'href="/wiki/Categoria:([^"#]+)"',
            re.IGNORECASE,
        )

        categorias = []
        vistos = set()

        for categoria in padrao.findall(self.html):

            categoria_limpa = html.unescape(unquote(categoria))
            categoria_limpa = categoria_limpa.replace("_", " ").strip()

            if categoria_limpa and categoria_limpa.lower() not in vistos:

                vistos.add(categoria_limpa.lower())
                categorias.append(categoria_limpa)

        return categorias

    def listar_referencias(self) -> List[str]:
        """Extrai referências da seção Bibliografia ou Referências."""

        padrao_secao = re.compile(
            r'<h2[^>]*>(.*?)</h2>(.*?)(?=<h2)',
            re.IGNORECASE | re.DOTALL
        )

        referencias = []
        vistos = set()

        for titulo_html, conteudo in padrao_secao.findall(self.html):

            titulo = self._limpar_html(titulo_html).lower()

            if "bibliografia" in titulo or "referências" in titulo or "referencias" in titulo:

                padrao_li = re.compile(
                    r'<li[^>]*>(.*?)</li>',
                    re.IGNORECASE | re.DOTALL
                )

                for item_html in padrao_li.findall(conteudo):

                    texto = self._limpar_html(item_html)

                    texto = re.sub(r'↑+', '', texto).strip()

                    if not texto:
                        continue

                    chave = texto.lower()

                    if chave not in vistos:

                        vistos.add(chave)
                        referencias.append(texto)

        return referencias

    def contar_referencias(self) -> int:

        return len(self.listar_referencias())