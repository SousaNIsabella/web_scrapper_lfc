import html
import re
from typing import List
from urllib.parse import unquote

import requests


class WikipediaRegexScraper:
    """Web scraper da Wikipédia usando expressões regulares."""

    # Regex para validar URLs de artigos da Wikipédia em português
    URL_REGEX = re.compile(
        r"^https?://pt\.wikipedia\.org/wiki/[A-Za-z0-9_%()\-.,~!$&'*/=+:;áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ\u00C0-\u017F]+(?:#[^\s]*)?$",
        re.IGNORECASE,
    )

    def __init__(self, url: str):
        # Guarda a URL informada
        self.url = url.strip()
        # Guarda o HTML baixado
        self.html = ""

    @classmethod
    def validar_url(cls, url: str) -> bool:
        """Valida se a URL pertence a um artigo da Wikipédia em português."""
        return bool(cls.URL_REGEX.fullmatch(url.strip()))

    def baixar_pagina(self) -> None:
        """Baixa o HTML da página."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0 Safari/537.36"
            )
        }

        resposta = requests.get(self.url, headers=headers, timeout=20)
        resposta.raise_for_status()
        self.html = resposta.text

    @staticmethod
    def _limpar_html(texto: str) -> str:
        """Remove tags HTML, decodifica entidades e normaliza espaços."""
        texto = re.sub(r"<[^>]+>", " ", texto)
        texto = html.unescape(texto)
        texto = re.sub(r"\[[0-9]+\]", " ", texto)  # remove marcas como [1], [2]
        texto = re.sub(r"\beditar\b", " ", texto, flags=re.IGNORECASE)
        texto = re.sub(r"\s+", " ", texto)
        return texto.strip()

    def obter_titulo(self) -> str:
        """Extrai o título principal do artigo."""
        padrao = re.compile(
            r'<h1[^>]*id="firstHeading"[^>]*>(.*?)</h1>',
            re.IGNORECASE | re.DOTALL,
        )
        encontrado = padrao.search(self.html)
        if encontrado:
            return self._limpar_html(encontrado.group(1))
        return ""

    def _extrair_bloco_conteudo(self) -> str:
        """Extrai a parte principal do conteúdo do artigo."""
        padrao = re.compile(
            r'(<div[^>]*id="mw-content-text"[^>]*>.*?)(?:<div[^>]*id="catlinks"|<footer|</body>)',
            re.IGNORECASE | re.DOTALL,
        )
        encontrado = padrao.search(self.html)
        if encontrado:
            return encontrado.group(1)
        return self.html

    def obter_primeiro_paragrafo(self) -> str:
        """Extrai o primeiro parágrafo relevante do artigo."""
        conteudo = self._extrair_bloco_conteudo()

        padrao_paragrafos = re.compile(
            r'<p[^>]*>(.*?)</p>',
            re.IGNORECASE | re.DOTALL,
        )

        for paragrafo_html in padrao_paragrafos.findall(conteudo):
            texto = self._limpar_html(paragrafo_html)
            if texto and len(texto) > 40:
                return texto

        return ""

    def _extrair_bloco_toc(self) -> str:
        """Extrai o bloco do índice do artigo."""
        padroes = [
            re.compile(
                r'(<nav[^>]*id="vector-toc"[^>]*>.*?</nav>)',
                re.IGNORECASE | re.DOTALL,
            ),
            re.compile(
                r'(<div[^>]*id="toc"[^>]*>.*?</div>)',
                re.IGNORECASE | re.DOTALL,
            ),
            re.compile(
                r'(<section[^>]*class="[^"]*vector-toc[^"]*"[^>]*>.*?</section>)',
                re.IGNORECASE | re.DOTALL,
            ),
        ]

        for padrao in padroes:
            encontrado = padrao.search(self.html)
            if encontrado:
                return encontrado.group(1)

        return ""

    def listar_topicos_indice(self) -> List[str]:
        """Lista os tópicos do índice juntando índice visual e cabeçalhos reais."""
        topicos = []
        vistos = set()

        # 1) Tenta pegar do índice visual da Wikipédia
        bloco_toc = self._extrair_bloco_toc()

        if bloco_toc:
            padrao_links_indice = re.compile(
                r'<a[^>]*href="#[^"]+"[^>]*>(.*?)</a>',
                re.IGNORECASE | re.DOTALL,
            )

            for item_html in padrao_links_indice.findall(bloco_toc):
                texto = self._limpar_html(item_html)
                texto = re.sub(r'^\d+(?:\.\d+)*\s*', '', texto).strip()

                if not texto:
                    continue

                if texto.lower() in {
                    "conteúdos",
                    "início",
                    "alternar o índice",
                    "ocultar",
                    "mostrar",
                }:
                    continue

                if len(texto) < 2:
                    continue

                if texto.lower() not in vistos:
                    vistos.add(texto.lower())
                    topicos.append(texto)

        # 2) Pega os cabeçalhos reais das seções e subseções
        conteudo = self._extrair_bloco_conteudo()

        padrao_cabecalhos = re.compile(
            r'<h([2-6])[^>]*>(.*?)</h\1>',
            re.IGNORECASE | re.DOTALL,
        )

        for _, bloco_html in padrao_cabecalhos.findall(conteudo):
            texto = self._limpar_html(bloco_html)
            texto = re.sub(r'^\d+(?:\.\d+)*\s*', '', texto).strip()

            if not texto:
                continue

            if texto.lower() in {
                "conteúdos",
                "início",
                "alternar o índice",
                "editar",
                "ocultar",
                "mostrar",
            }:
                continue

            if len(texto) < 2:
                continue

            if texto.lower() not in vistos:
                vistos.add(texto.lower())
                topicos.append(texto)

        return topicos

    def listar_imagens(self) -> List[str]:
        """Lista os nomes dos arquivos de imagem encontrados no artigo."""
        extensoes = r'(?:svg|png|jpe?g|gif|webp|tiff?)'

        padroes = [
            re.compile(
                rf'(?:Ficheiro|Arquivo):([^"<>|]+?\.{extensoes})',
                re.IGNORECASE,
            ),
            re.compile(
                rf'/[^"\s>]+/([^/"\s>]+?\.{extensoes})(?:\?|")',
                re.IGNORECASE,
            ),
        ]

        imagens = []
        vistos = set()

        for padrao in padroes:
            for nome in padrao.findall(self.html):
                nome_limpo = html.unescape(unquote(nome)).strip()

                if nome_limpo and nome_limpo.lower() not in vistos:
                    vistos.add(nome_limpo.lower())
                    imagens.append(nome_limpo)

        return imagens

    def listar_links_artigos(self) -> List[str]:
        """Lista links para outros artigos da Wikipédia citados no conteúdo."""
        conteudo = self._extrair_bloco_conteudo()

        padrao_links = re.compile(
            r'href="/wiki/([^"#?:]+)"',
            re.IGNORECASE,
        )

        links = []
        vistos = set()

        for destino in padrao_links.findall(conteudo):
            destino = html.unescape(unquote(destino)).strip()

            if not destino or ':' in destino:
                continue

            if destino.startswith(("Ajuda", "Especial", "Wikipédia", "Portal", "Categoria")):
                continue

            url_completa = f"https://pt.wikipedia.org/wiki/{destino}"

            if url_completa.lower() not in vistos:
                vistos.add(url_completa.lower())
                links.append(url_completa)

        return links

    def listar_categorias(self) -> List[str]:
        """Lista as categorias do artigo."""
        padrao = re.compile(
            r'href="/wiki/Categoria:([^"#]+)"',
            re.IGNORECASE,
        )

        categorias = []
        vistos = set()

        for categoria in padrao.findall(self.html):
            categoria_limpa = html.unescape(unquote(categoria)).replace("_", " ").strip()

            if categoria_limpa and categoria_limpa.lower() not in vistos:
                vistos.add(categoria_limpa.lower())
                categorias.append(categoria_limpa)

        return categorias

    def _extrair_bloco_referencias(self) -> str:
        """Extrai a área do HTML onde ficam as referências."""
        padroes = [
            re.compile(
                r'(<ol[^>]*class=["\'][^"\']*references[^"\']*["\'][^>]*>.*?</ol>)',
                re.IGNORECASE | re.DOTALL,
            ),
            re.compile(
                r'(<div[^>]*class=["\'][^"\']*reflist[^"\']*["\'][^>]*>.*?</div>)',
                re.IGNORECASE | re.DOTALL,
            ),
        ]

        for padrao in padroes:
            encontrado = padrao.search(self.html)
            if encontrado:
                return encontrado.group(1)

        return self.html


    def listar_referencias(self) -> List[str]:
        """Lista as referências bibliográficas do artigo."""
        bloco = self._extrair_bloco_referencias()

        padroes_itens = [
            re.compile(
                r'<li[^>]*\bid=["\']cite_note[^"\']*["\'][^>]*>(.*?)</li>',
                re.IGNORECASE | re.DOTALL,
            ),
            re.compile(
                r'<cite\b[^>]*>(.*?)</cite>',
                re.IGNORECASE | re.DOTALL,
            ),
        ]

        referencias = []
        vistos = set()

        for padrao in padroes_itens:
            encontrados = padrao.findall(bloco)

            for item_html in encontrados:
                texto = self._limpar_html(item_html)
                texto = texto.replace("^", "").strip()

                if not texto:
                    continue

                if len(texto) < 15:
                    continue

                chave = texto.lower()
                if chave not in vistos:
                    vistos.add(chave)
                    referencias.append(texto)

            if referencias:
                break

        return referencias
    
    def contar_referencias(self) -> int:
        """Conta quantas referências foram encontradas."""
        return len(self.listar_referencias())