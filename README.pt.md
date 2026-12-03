# Datacool

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · **Português**

O Datacool permite trabalhar com uma IA externa (ChatGPT, Claude, Mistral…) sobre documentos confidenciais sem lhe entregar os nomes, contactos, números e montantes que eles contêm.

Funciona no seu computador ou no seu servidor. Substitui cada informação sensível por um token e guarda a correspondência cifrada do seu lado. Quando a resposta da IA chega, repõe os valores reais no lugar dos tokens.

```
Antes     Reunião de 12 de março com Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Enviado   Reunião de 12 de março com [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Resposta  [[PER_3F9A1C2B]] tem de aprovar a adenda antes do fim do mês.
Reposto   Claire Moreau tem de aprovar a adenda antes do fim do mês.
```

Os tokens mantêm-se iguais de um documento para outro dentro de um projeto, por isso a IA consegue acompanhar quem faz o quê sem saber quem são.

> A pseudonimização reversível não é anonimização. O Datacool reduz o que sai do seu ambiente; não garante a conformidade com o RGPD e não deteta tudo (ver [Limitações](#limitações)).

## Dois produtos

| | Para quê | Onde | Começar |
|---|---|---|---|
| **Datacool Studio** | Documentos: PDF, Word, folhas de cálculo, digitalizações. Deposita-os, revê a lista de referências, exporta a versão protegida e depois repõe a resposta. | No seu Mac ou no seu servidor | [Instalar localmente (Mac)](#instalar-localmente-mac) |
| **Datacool para Chrome** | Conversas no Claude, no ChatGPT e no Gemini. Cada mensagem é revista num painel lateral antes de sair, e a resposta aparece aí com os nomes reais. | No seu navegador | [`extension/README.pt.md`](extension/README.pt.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Ambos usam o mesmo formato de token e as mesmas regras de deteção. O motor da extensão, o **Datacool Lite** ([`lite/`](lite/README.md)), é uma biblioteca TypeScript sem dependências que outras aplicações podem integrar.

O resto deste documento trata do Studio; a extensão tem o seu próprio [README](extension/README.pt.md). As interfaces dos dois produtos estão disponíveis em francês, inglês, espanhol, alemão, italiano e português, de acordo com o idioma do navegador.

## Como funciona (Studio)

1. Importação de PDF (texto ou digitalizado), DOCX, TXT, Markdown, imagens, CSV, XLSX e JSON. O formato é reconhecido pelo conteúdo do ficheiro, seja qual for a extensão, e cada ficheiro é cifrado logo que chega.
2. Deteção, por vários motores que se complementam: regras e validadores (IBAN, SIREN, e-mails, números de telefone…), o modelo GLiNER executado localmente para nomes de pessoas e organizações, um dicionário próprio do projeto e, por fim, a propagação de valores já conhecidos.
3. Construção da lista de referências: cada pessoa, organização ou número torna-se uma entidade com um token único. As variantes prováveis ("C. Moreau", "Moreau" sozinho) são sugeridas para ligação, e a decisão é sua.
4. Exportação controlada. Uma segunda passagem volta a ler cada ficheiro pseudonimizado e retém qualquer um que ainda contenha um valor suspeito. Se o motor de deteção não estiver disponível, nada sai.
5. Reposição: cola a resposta da IA e os tokens do projeto são substituídos pelos valores reais, localmente. Os tokens desconhecidos ou alterados são assinalados.

Nas folhas de cálculo, regras por coluna escolhem a transformação: token, valor fictício, intervalo de montante, deslocação de data, remoção ou mantido tal como está.

Tudo passa por uma API HTTP (`/api/v1`). A interface web é apenas um cliente dessa API, por isso outra aplicação pode chamar o Datacool como serviço privado.

## Tecnologias

| Camada | Escolha |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, migrações Alembic |
| Deteção | GLiNER `gliner_multi-v2.1` (local, offline), regras e validadores próprios |
| OCR | Apple Vision no Mac, Tesseract num contentor |
| Cifragem | AES-256-GCM (biblioteca `cryptography`), uma chave por projeto, protegida por uma chave mestra guardada no porta-chaves do macOS ou num ficheiro secreto |
| Interface | React, Vite, Tailwind, servida pela API na mesma porta |
| Ferramentas | uv (Python), npm (interface), pytest |
| Implementação em servidor | Docker, Caddy (HTTPS) |

Nenhuma chamada a um LLM externo, nenhuma telemetria, nenhum tipo de letra ou script carregado da Internet.

## Instalar localmente (Mac)

Requisitos: um Mac com Apple Silicon e 8 GB de memória, [uv](https://docs.astral.sh/uv/) e Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

A instalação descarrega o Python 3.12, as dependências e o modelo GLiNER (cerca de 1,2 GB). Depois disso, o Datacool funciona sem Internet.

Abra http://127.0.0.1:8765. A documentação interativa da API está em http://127.0.0.1:8765/api/v1/docs. O Datacool só escuta em 127.0.0.1.

O modelo GLiNER (cerca de 2,6 GB em memória) só é carregado na primeira deteção e é descarregado após 15 minutos sem utilização; a deteção seguinte espera então cerca de 10 s.

No primeiro arranque, é criada uma chave mestra no porta-chaves do macOS (serviço `fr.datacool.app`). **Sem ela, os projetos não podem ser lidos.** Os dados ficam em `~/Library/Application Support/Datacool/`.

Pormenores e resolução de problemas: [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Instalação em servidor (Linux, Docker): [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md). Estes guias estão em francês.

### Experimentar com o corpus fictício

O repositório contém um conjunto de documentos inventados (a empresa Nova Industrie: contrato, atas de reunião, exportação de CRM, contrato de arrendamento digitalizado…) com armadilhas propositadas, descritas em `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Depois abra o projeto na interface, execute o tratamento, reveja a lista de referências e exporte.

### Desenvolver

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

Para trabalhar na interface com recarregamento automático, execute o Vite num segundo terminal (http://127.0.0.1:5173, a API é acedida através do proxy do Vite). O servidor tem então de aceitar essa origem: acrescente `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` ao comando anterior.

```bash
cd frontend && npm ci && npm run dev
```

Testes (sem acesso à rede de saída):

```bash
cd backend && uv run pytest
```

`uv run datacool --help` lista o resto: cópias de segurança, rotação de chaves, contas de serviço, modelos, medições de desempenho.

## Limitações

- A deteção é imperfeita: nos nossos conjuntos fictícios, encontra entre 83 e 97% das menções protegidas, consoante o conjunto (`docs/BENCHMARK.md`). O que nenhum motor deteta sai em claro: reveja a lista de referências antes de exportar.
- Um cargo, um local ou um número deixado em claro pode bastar para reconhecer alguém (identificação indireta).
- A perda da chave mestra torna os dados irrecuperáveis. A cópia de segurança e a rotação dessa chave são procedimentos manuais.
- Ainda não verificado em condições reais: instalação num Mac acabado de configurar, imagem amd64, implementação na Scaleway.
- Extensão para Chrome: protege apenas texto (um ficheiro anexado com o botão do site segue tal como está). Sem o seu modelo de deteção, um nome que não esteja no dicionário e não tenha forma reconhecível sai em claro.

Lista completa: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Avanço por fase: [`ROADMAP.md`](ROADMAP.md).

## Documentação

Os documentos abaixo estão em francês.

| Ficheiro | Conteúdo |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Módulos, modelo de dados, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Medidas de segurança, modelo de ameaças |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | Contratos da API v1 |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Medições de deteção e de desempenho |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Implementação como serviço privado |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Dependências e licenças |
| [`docs/adr/`](docs/adr/) | Decisões de arquitetura |
| [`extension/README.pt.md`](extension/README.pt.md) | Extensão para Chrome: instalação, utilização, testes (em português) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, o motor TypeScript |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Especificação do produto, decisões de UX |
| [`TEST_PLAN.md`](TEST_PLAN.md) | O que os testes cobrem |

## Licença

Apache 2.0, ver [`LICENSE`](LICENSE) e [`NOTICE`](NOTICE). O modelo GLiNER, descarregado na instalação, tem a sua própria licença (Apache 2.0).
