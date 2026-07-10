Multi-Sites Web Scraper 
Sistema automatizado de coleta de preços em múltiplos e-commerces brasileiros - Projeto Yellow Belt Vivo

[![Python](https://img.shields.io/
[![Selenium](https://img.shields.mg.shields.io 👥 Equipe do Projeto

Este projeto foi desenvolvido em equipe para o Yellow Belt da Vivo:

@brubeatriz - Desenvolvimento principal e integração

@Gabriellemllo - Desenvolvimento e testing

@VitoriaAb - Desenvolvimento principal e integração

@Nascimento25 - Pesquisa e validação

🎯 Descrição
Sistema profissional de web scraping desenvolvido para o Yellow Belt da Vivo, que coleta automaticamente informações de produtos (nome, preços à vista e parcelado, URLs) em 3 e-commerces brasileiros (Magazine Luiza, Amazon e Americanas), processando cada site sequencialmente por produto.

🏪 E-commerces Suportados
Site	Status	Taxa de Sucesso	Observações
Magazine Luiza	✅ Ativo	~70%	Validação de marca + similaridade
Amazon Brasil	✅ Ativo	~40%	Sistema híbrido Selenium + Requests
Americanas	✅ Ativo	~50%	Aguarda carregamento JavaScript
⚡ Funcionalidades
🚀 Core Features
Processamento sequencial - roda os 3 sites, um após o outro, para cada produto da lista

Validação inteligente - Fuzzy matching para encontrar produtos similares

Anti-bot protection - User agents rotativos e delays otimizados

Relatórios detalhados - Taxa de sucesso por site em tempo real

🔧 Recursos Técnicos
Selenium WebDriver com configurações otimizadas por site

Requests + BeautifulSoup como fallback para Amazon

Detecção automática de formatos de arquivo (CSV/Excel)

Tratamento robusto de timeouts e erros

Logs detalhados para debugging

📊 Saída de Dados
Formato Excel (.xlsx) organizado por colunas

Dados coletados: Modelo, Preço à Vista, Preço Parcelado, URL

Backup automático com timestamp

Relatório de performance por site

🛠️ Instalação
Pré-requisitos
Python 3.8+

Google Chrome instalado

Conexão com internet estável

1. Clone o repositório
```bash
git clone https://github.com/brubeatriz/multi-sites-web-scraper.git
cd multi-sites-web-scraper
```
2. Instale as dependências
```bash
pip install -r requirements.txt
```
3. Prepare sua lista de produtos
Crie um arquivo lista_produtos.csv ou lista_produtos.xlsx com uma coluna contendo os produtos:

text
produto
AirPods 4
Caixa de Som JBL
iPhone 15
Smart TV Samsung 55"
Notebook Dell
🚀 Como Usar
Execução Básica
bash
python magalu_scraper.py
Opções Disponíveis
Todos os 5 sites (Recomendado)

Sites específicos (selecionar manualmente)

Modo teste (apenas 5 produtos)

Exemplo de Uso
```bash
$ python magalu_scraper.py
🏢 MULTI-SITES SCRAPER V2.0 - PROJETO YELLOW BELT VIVO
📁 Arquivo encontrado: lista_produtos.xlsx
📦 50 produtos detectados
```

⚙️ CONFIGURAÇÕES:
```bash
1. Rodar lista completa
2. Teste rápido (3 produtos)
Escolha uma opção: 1

🚀 PROCESSAMENTO INICIADO
📦 Produtos: 50
🌐 Sites: MAGALU, AMERICANAS, AMAZON
⚡ Total de buscas: 150

[1/50] iPhone 15
MAGALU: iPhone 15 Apple → ✅ Apple iPhone 15 128GB...
AMERICANAS: iPhone 15 Apple → ✅ Apple iPhone 15 (128 GB)...
AMAZON: iPhone 15 Apple → ✅ Apple iPhone 15...
...
```

📈 Performance
Estatísticas Típicas
Velocidade: variável, já que os sites são processados sequencialmente (não em paralelo)

Taxa geral: ~55% de sucesso

Melhor site: Magazine Luiza (~70%)

Mais desafiador: Amazon (~40% devido a proteções)

Otimizações Implementadas
Timeouts otimizados: Diferentes por site

Memory-efficient: Fecha o navegador automaticamente após cada produto/site

Bloqueio de imagens: Acelera o carregamento das páginas
Modo Debug
python
# HEADLESS_MODE já vem como False por padrão no topo do arquivo (magalu_scraper.py),
# então o Chrome abre visível a cada execução. Para rodar sem interface gráfica,
# mude a constante no início do arquivo:
HEADLESS_MODE = True
Limitar Produtos
python
# Testar com poucos produtos
```bash
scraper = MultiSiteScraper()
scraper.run(filepath, max_products=10)
📁 Estrutura do Projeto
text
multi-sites-web-scraper/
├── magalu_scraper.py          # Script principal
├── lista_produtos.xlsx        # Lista de produtos (exemplo)
├── requirements.txt           # Dependências Python
├── .gitignore                # Arquivos ignorados pelo Git
├── README.md                 # Este arquivo
└── resultado_magalu_amer_amazon_YYYYMMDD-HHMM.xlsx   # Arquivo de saída, salvo na raiz do projeto ao final da execução
```
🛡️ Recursos de Segurança
Rate limiting - Delays entre requisições

User-agent rotation - Diferentes por site

Error handling - Recuperação automática de falhas

Resource cleanup - Fecha navegadores automaticamente

Respectful scraping - Não sobrecarrega os servidores

📊 Exemplo de Saída
produto_buscado	magalu_modelo	magalu_preco_vista	amazon_modelo	amazon_preco_vista
AirPods 4	Apple AirPods 4	R$ 1.709,10	Apple AirPods (4ª geração)	R$ 1.799,00
JBL Flip 6	Caixa de Som JBL Flip 6	R$ 599,90	JBL Flip 6 Bluetooth	R$ 649,99
⚠️ Limitações e Considerações
Limitações Técnicas
Amazon: Proteção anti-bot agressiva (~40% sucesso)

Dependência de estrutura: Sites podem mudar layout

Velocidade: Limitada para não sobrecarregar servidores

Chrome: Requer Google Chrome instalado

Uso Responsável
Respeite os termos de uso dos sites

Use com moderação - evite requisições excessivas

Dados para uso pessoal - não redistribuir dados coletados

Considere APIs oficiais quando disponíveis

🔄 Futuras Melhorias
 Mais sites: Submarino, Shoptime, Extra

 Proxy rotation: Para maior anonimato

 API REST: Interface web para uso remoto

 Base de dados: SQLite para histórico

 Notificações: Email/Telegram de conclusão

 Dashboard: Interface gráfica de resultados

🤝 Contribuição
Contribuições são bem-vindas! Por favor:

Fork o projeto

Crie uma branch para sua feature (git checkout -b feature/AmazingFeature)

Commit suas mudanças (git commit -m 'Add some AmazingFeature')

Push para a branch (git push origin feature/AmazingFeature)

Abra um Pull Request

🏢 Sobre o Projeto Yellow Belt Vivo
Este projeto foi desenvolvido como parte do programa Yellow Belt da Vivo, focando na aplicação de metodologias ágeis e tecnologias de automação para solução de problemas reais do mercado de e-commerce.

Objetivos do Projeto:
✅ Automação de coleta de dados em múltiplas plataformas

✅ Análise comparativa de preços e produtos

✅ Otimização de processos através de threading

✅ Aplicação de boas práticas de desenvolvimento

📄 Licença
Este projeto está sob a licença MIT. Veja o arquivo LICENSE para detalhes.

🙏 Agradecimentos
Vivo - Pelo programa Yellow Belt

Equipe - Colaboração excepcional

Selenium - Framework de automação web

Python Community - Ferramentas e bibliotecas

