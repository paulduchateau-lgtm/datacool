# Extensão Datacool para Chrome

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · **Português**

Antes de uma mensagem seguir para o Claude, o ChatGPT ou o Gemini, a extensão substitui os nomes do seu dicionário, os e-mails, os números de telefone e os identificadores por códigos (`[[PER_5A1B2C]]`). O painel lateral mostra o que vai ser substituído e, depois, a resposta com os nomes reais. Tudo fica no navegador.

## Instalar

1. Descarregue o zip da [página de versões](https://github.com/paulduchateau-lgtm/datacool/releases/latest) e descompacte-o numa pasta que vai manter (o Chrome lê a extensão a partir dessa pasta).
2. No Chrome, abra `chrome://extensions` e ative o modo de programador (no canto superior direito).
3. Clique em «Carregar expandida» e escolha a pasta descompactada (a que contém `manifest.json`).
4. Fixe o ícone do datacool e, depois, recarregue os separadores do Claude, do ChatGPT ou do Gemini que já estavam abertos.

Cada versão indica a impressão digital SHA-256 do zip. Para atualizar: substitua o conteúdo da mesma pasta, clique no botão de recarregar da extensão em `chrome://extensions` e, depois, recarregue os separadores abertos. O seu cofre e o seu dicionário são mantidos. Carregá-la a partir de outra pasta cria uma nova extensão, com um cofre vazio.

A partir do código-fonte:

```bash
cd extension
npm install
npm run build
```

Depois carregue `extension/dist` da mesma forma.

## Utilizar

1. Clique no ícone: o painel abre-se. Escolha uma frase-passe (pelo menos 12 caracteres). Não é guardada em lado nenhum: se a esquecer, os códigos já criados deixam de poder ser lidos.
2. Em «Dicionário e definições», indique as pessoas, empresas e projetos a substituir sempre, com as suas alcunhas (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Também pode importar um ficheiro JSON `[{ "category": "PER", "term": "…" }]`.
3. Escreva no site como habitualmente, com o painel aberto. Quando envia, o painel mostra o que vai ser substituído: «Enviar a versão protegida» ou «Cancelar».
4. A resposta em claro aparece no painel, em «Última resposta, em claro».

A interface segue a língua do navegador (francês, inglês, espanhol, alemão, italiano, português); «Dicionário e definições» permite escolher outra.

### Em qualquer site

O Claude, o ChatGPT e o Gemini estão protegidos de origem: o envio é intercetado. Para outro site (um CRM, um webmail, o Mission OS…), abra o painel nesse site e clique em «Ativar neste site». O Chrome pede acesso apenas a esse site; «Desativar neste site» retira-o.

Num site que ativou, aparece um botão «Proteger» no canto do campo onde está a escrever (área de texto, campo de texto, editor avançado; nunca um campo de palavra-passe). Substitui o texto do campo pela sua versão protegida, após revisão no painel. Depois envia com o próprio botão do site: num site desconhecido, o datacool não adivinha o que desencadeia um envio, por isso nunca envia nada sozinho. Atalho: ⌘⇧E (Ctrl+Shift+E), que pode alterar em `chrome://extensions/shortcuts`.

Para ler uma resposta em claro, selecione-a na página e, depois, clique em «Ler a seleção» no painel.

O site guarda o que recebe: os códigos. Numa aplicação que guarda os seus dados (o Mission OS, um CRM), as suas próprias funcionalidades (pesquisa, fichas, ligações entre pessoas) funcionam então sobre códigos, e só a extensão os consegue ler de volta.

### Variantes: erros de escrita, iniciais, um nome sozinho

A extensão lembra-se das pessoas, empresas e projetos que já viu (dicionário e mensagens anteriores, no cofre cifrado). Uma variante recebe o mesmo código que o nome completo: "JM" ou "Jean-Michel" para Jean-Michel Bernard, "Marchetti" para Hélène Marchetti, "nova industires" para Nova Industrie. A IA vê assim uma só pessoa, e a resposta volta com o nome completo. O painel mostra cada ligação e o seu motivo; «separar» dá à variante o seu próprio código. Se vários nomes conhecidos corresponderem, nada é ligado.

### Deteção de nomes sem dicionário

Em «Dicionário e definições», secção «Deteção de nomes»: descarregue do Hugging Face (580 MB) ou importe o ficheiro `model_fp16.onnx` de `onnx-community/gliner_multi-v2.1`. O tamanho e a impressão digital são verificados e, depois, a deteção é ativada. O modelo encontra pessoas, empresas e projetos que não estão no dicionário, no navegador, sem enviar nada. Primeiro envio: cerca de 2 segundos de carregamento; depois disso, menos de 100 ms. Não encontra tudo: o dicionário continua a ser útil para alcunhas e nomes isolados. Se o modelo não puder ser executado, nada é enviado.

A ter em conta:

- Painel fechado, cofre bloqueado ou caixa de texto não encontrada: nada é enviado.
- Num site que ativou, nada é intercetado: se enviar sem clicar em «Proteger», o texto segue tal como está.
- Tudo o que escrever na caixa de texto do site é visto pelo site antes do envio. Para texto sensível, escreva-o em «Escrever aqui», no painel.
- Os ficheiros não são protegidos.
- Sem a deteção de nomes, um nome que não esteja no dicionário e não tenha forma reconhecível ("M. Durand", "Sophie Garnier", "Durand SAS") sai tal como está.
- Após cada atualização da extensão, recarregue os separadores que já estavam abertos.

Decisões e limitações (em francês): [`../docs/adr/0021-extension-navigateur.md`](../docs/adr/0021-extension-navigateur.md), [`../docs/adr/0022-lite-resolution-des-variantes.md`](../docs/adr/0022-lite-resolution-des-variantes.md).

## Desenvolvimento

```bash
npm test          # motor, cofre IndexedDB, frase-passe, dicionário, línguas
npm run e2e       # extensão carregada no Chromium: uma página que imita um site de chat e uma página comum (modo qualquer site)
DATACOOL_GLINER_FP16=/path/model_fp16.onnx npm run e2e   # também: o modelo real, dicionário vazio
npm run typecheck
```

`npm run build:dev` acrescenta `localhost` e `127.0.0.1` aos sites abrangidos, para as páginas de teste (`test/e2e/bench.html` em 127.0.0.1, `test/e2e/generic.html` em localhost). Os seletores de cada site conhecido estão em `src/content/sites.ts`; os textos da interface estão em `src/i18n.ts`.
