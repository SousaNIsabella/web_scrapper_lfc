from wiki import WikipediaRegexScraper

url = "https://pt.wikipedia.org/wiki/Revolução_de_1930"

scraper = WikipediaRegexScraper(url)
scraper.baixar_pagina()

# Salvar HTML completo
with open('pagina_completa.html', 'w') as f:
    f.write(scraper.html)

print("HTML completo salvo em pagina_completa.html")