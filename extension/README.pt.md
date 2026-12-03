# Extensão Datacool para Chrome

[Français](README.md) · [English](README.en.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · **Português**

Antes de uma mensagem seguir para o Claude, o ChatGPT ou o Gemini, a extensão substitui os nomes do seu dicionário, os e-mails, os números de telefone e os identificadores por códigos (`[[PER_5A1B2C]]`). O painel lateral mostra o que vai ser substituído e, depois, a resposta com os nomes reais. Tudo fica no navegador.

## Instalar

Conte com cinco minutos, mais a transferência do modelo de deteção (580 MB).

### 1. Adicioná-la ao Chrome

1. Abra a [página do datacool na Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) e clique em «Adicionar ao Chrome» e depois em «Adicionar extensão».
2. Se a proteção melhorada da Navegação segura estiver ativada no Chrome, aparece uma janela de aviso. O Chrome mostra-a para qualquer extensão de uma conta de programador recente; não indica um problema no datacool. Continue a instalação.
3. Para manter o ícone à vista, clique na peça de puzzle à direita da barra de endereço e depois no pin ao lado do datacool.
4. Recarregue os separadores do Claude, ChatGPT ou Gemini que já estavam abertos.

### 2. Prepará-la

1. Clique no ícone do datacool: o painel abre à direita da página.
2. Escolha uma frase secreta com pelo menos 12 caracteres e clique em «Criar o cofre». Não fica guardada em lado nenhum: se a esquecer, os códigos já criados deixam de poder ser traduzidos de volta.
3. As definições abrem em «Deteção de nomes». Clique em «Transferir do Hugging Face (580 MB)» e aceite o acesso a huggingface.co que o Chrome pede para esta transferência. **Sem este modelo, só são substituídos os nomes do seu dicionário, os e-mails, os telefones e os identificadores**: um nome como «Paul» sai em claro. Enquanto o modelo faltar, o painel indica-o no topo.
4. Opcional: no mesmo separador, liste as pessoas, empresas e projetos a substituir sempre, com as suas alcunhas (`PER: Hélène Marchetti`, `PER: Hélène`, `ORG: Nova Industrie`). Também pode importar um ficheiro JSON `[{ "category": "PER", "term": "…" }]`.

### Atualizar

O Chrome atualiza sozinho as extensões da Chrome Web Store. O cofre e o dicionário mantêm-se.

### Versão do GitHub (modo de programador)

Para experimentar uma versão ainda não publicada na Chrome Web Store. Tem um identificador diferente da versão da loja, por isso tem o seu próprio cofre, vazio de início: exporte o dicionário de uma e importe-o na outra. Nunca deixe as duas ativas ao mesmo tempo: cada uma intercetaria o envio.

#### 1. Obter a pasta da extensão

1. Abra a [versão mais recente](https://github.com/paulduchateau-lgtm/datacool/releases/latest). Em «Assets», clique em `datacool-extension-<versão>.zip`.
2. Descompacte o zip (duplo clique no Mac; clique direito e depois «Extrair tudo» no Windows). Obtém uma pasta que contém `manifest.json`.
3. Guarde esta pasta onde vai ficar, por exemplo em `Documentos`. O Chrome lê a extensão a partir desta pasta sempre que arranca: se for movida ou apagada, a extensão desaparece.

#### 2. Adicioná-la ao Chrome

1. Escreva `chrome://extensions` na barra de endereço.
2. No canto superior direito, ative o modo de programador («Developer mode»).
3. Clique no botão para carregar uma extensão descompactada («Load unpacked») e escolha a pasta do passo 1.
4. O datacool aparece na lista. Para manter o ícone à vista, clique na peça de puzzle à direita da barra de endereço e depois no pin ao lado do datacool.
5. Recarregue os separadores do Claude, ChatGPT ou Gemini que já estavam abertos.

#### Atualizar a versão do GitHub

Transfira o novo zip e substitua o conteúdo da **mesma pasta**. Em `chrome://extensions`, clique no botão de recarregar do datacool e recarregue os separadores abertos. O cofre e o dicionário mantêm-se. Carregar a extensão a partir de outra pasta cria uma nova, com o cofre vazio. Cada versão indica a impressão digital SHA-256 do zip.

### A partir do código-fonte

```bash
cd extension
npm install
npm run build
```

Depois carregue `extension/dist` da mesma forma.

## Utilizar

1. Escreva no Claude, ChatGPT ou Gemini como de costume, com o painel aberto.
2. Ao enviar, o painel mostra o que vai ser substituído: «Enviar a versão protegida» ou «Cancelar».
3. A resposta aparece em claro no painel, em «Última resposta, em claro».

Na primeira mensagem de uma conversa que contém códigos, o datacool acrescenta uma frase que explica à IA que são pseudónimos a reutilizar tal como estão. Sem ela, a IA começa muitas vezes por estranhar. Desativa-se em «Dicionário e definições».

A interface segue a língua do navegador (francês, inglês, espanhol, alemão, italiano, português); «Dicionário e definições» permite escolher outra.

### Em qualquer site

O Claude, o ChatGPT e o Gemini estão protegidos de origem: o envio é intercetado. Para outro site (um CRM, um webmail, o Mission OS…), clique no ícone do datacool na barra de ferramentas do Chrome, estando nesse site: o painel abre com o botão «Ativar neste site». Clique nele. O Chrome pede acesso apenas a esse site; «Desativar neste site» retira-o.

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
