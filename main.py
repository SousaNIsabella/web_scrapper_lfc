from requests.exceptions import RequestException

from wiki import WikipediaRegexScraper


def exibir_lista(titulo: str, itens: list[str]) -> None:
    """Exibe listas numeradas no terminal."""
    print(f"\n{titulo}")
    print("-" * len(titulo))

    if not itens:
        print("Nenhum resultado encontrado.")
        return

    for i, item in enumerate(itens, start=1):
        print(f"{i}. {item}")


def main() -> None:
    print("=== Web Scraper da Wikipédia com Expressões Regulares ===")

    # Pede a URL até o usuário digitar uma URL válida
    while True:
        url = input("Informe o link de um artigo da Wikipédia em português: ").strip()
        if WikipediaRegexScraper.validar_url(url):
            break
        print("URL inválida. Digite um link válido do domínio pt.wikipedia.org/wiki/...")

    scraper = WikipediaRegexScraper(url)

    # Tenta baixar a página
    try:
        scraper.baixar_pagina()
    except RequestException as erro:
        print(f"\nErro ao acessar a página: {erro}")
        return

    # Menu principal
    while True:
        print(
            "\nEscolha uma opção:\n"
            "1 - Mostrar o título do artigo\n"
            "2 - Mostrar o primeiro parágrafo do artigo\n"
            "3 - Listar os tópicos do índice do artigo\n"
            "4 - Listar os nomes dos arquivos de imagens presentes no artigo\n"
            "5 - Listar os links para outros artigos da Wikipédia citados no conteúdo\n"
            "6 - Listar as categorias do artigo\n"
            "7 - Listar as referências do artigo\n"
            "8 - Mostrar a quantidade de referências do artigo\n"
            "9 - Sair"
        )

        opcao = input("Opção: ").strip()

        if opcao == "1":
            titulo = scraper.obter_titulo()
            print("\nTítulo do artigo")
            print("----------------")
            print(titulo if titulo else "Título não encontrado.")

        elif opcao == "2":
            paragrafo = scraper.obter_primeiro_paragrafo()
            print("\nPrimeiro parágrafo")
            print("------------------")
            print(paragrafo if paragrafo else "Primeiro parágrafo não encontrado.")

        elif opcao == "3":
            exibir_lista("Tópicos do índice", scraper.listar_topicos_indice())

        elif opcao == "4":
            exibir_lista("Arquivos de imagem encontrados", scraper.listar_imagens())

        elif opcao == "5":
            exibir_lista("Links para outros artigos da Wikipédia", scraper.listar_links_artigos())

        elif opcao == "6":
            exibir_lista("Categorias do artigo", scraper.listar_categorias())

        elif opcao == "7":
            referencias = scraper.listar_referencias()
            print(f"\nReferências do artigo ({len(referencias)} encontradas)")
            print("-" * (26 + len(str(len(referencias)))))
            if referencias:
                for i, ref in enumerate(referencias, start=1):
                    print(f"{i}. {ref}")
            else:
                print("Nenhuma referência encontrada.")

        elif opcao == "8":
            quantidade = scraper.contar_referencias()
            print("\nQuantidade de referências")
            print("-------------------------")
            print(f"Total: {quantidade}")

        elif opcao == "9":   
            print("Encerrando o programa.")
            break

        else:
            print("Opção inválida. Tente novamente.")


if __name__ == "__main__":
    main()