# Ficha da Chrome Web Store, português

## Nome

datacool

## Descrição curta (112 de 132 caracteres)

A Chrome Web Store usa a descrição do manifesto (`_locales/pt/messages.json`, gerada por `build.mjs`). Não há nada a escrever.

> Pseudonimiza as suas mensagens antes do Claude, do ChatGPT e do Gemini, e repõe os nomes reais num painel local.

## Descrição longa

```text
O datacool substitui os nomes, e-mails, números e identificadores das suas mensagens por códigos antes de seguirem para o Claude, o ChatGPT ou o Gemini. Quando a resposta chega, o painel lateral mostra-a com os nomes reais. A tabela que liga cada código ao seu valor fica cifrada no seu navegador.

Como funciona
• Escreve como de costume. Ao enviar, o painel mostra o que vai ser substituído e o que o site vai receber: «Claire Martin» passa a [[PER_5A1B2C]]. Envia a versão protegida ou cancela.
• Uma variante mantém o mesmo código. «Claire», «Martin» ou um erro de escrita ficam ligados ao nome já visto, e o painel indica porquê.
• A resposta da IA aparece com os nomes reais no painel, não na página do site.
• Noutro site (um CRM, um webmail), ativa o datacool a partir do painel. O Chrome pede acesso apenas a esse site, e aparece um botão «Proteger» nos seus campos de escrita.

Deteção de nomes
O seu dicionário lista as pessoas, empresas e projetos a substituir sempre. Opcionalmente, um modelo de deteção (GLiNER, 580 MB, transferido do Hugging Face quando o pede) encontra também nomes que não estão no dicionário. Funciona no navegador.

O que fica consigo
A extensão não tem servidor, conta nem telemetria. O cofre é cifrado com uma chave derivada da sua frase secreta (PBKDF2, AES-256-GCM). Em caso de dúvida, nada sai: um cofre bloqueado, um painel fechado ou uma caixa de escrita que não se encontra bloqueiam o envio.

Limites
• Só texto: os ficheiros anexados não são protegidos.
• Sem o modelo, um nome que não está no dicionário sai tal como está. Com o modelo, alguns nomes ainda podem passar.
• O que escreve na caixa do site, o site vê antes do envio. Para um texto sensível, escreva na zona «Escrever aqui» do painel.
• Num site ativado, uma mensagem enviada sem clicar em «Proteger» sai tal como está.

Interface em francês, inglês, espanhol, alemão, italiano e português.

Código-fonte (Apache-2.0): https://github.com/paulduchateau-lgtm/datacool
Privacidade: https://datacool.ijen.fr/privacy.html
```
