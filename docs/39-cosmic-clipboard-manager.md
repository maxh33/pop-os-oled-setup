# COSMIC: histórico da área de transferência (equivalente ao Win+V)

Applet **Clipboard Manager** (`io.github.cosmic_utils.cosmic-ext-applet-clipboard-manager`, versão 0.1.0,
GPL-3.0), instalado em 30/11/2026 pelo remote flatpak `cosmic` do Pop!_OS, só para o usuário.

## Segurança: ler antes de ativar

O applet precisa do protocolo *data control* do Wayland, desativado por padrão no COSMIC. Com
`COSMIC_DATA_CONTROL_ENABLED=1`, **qualquer programa gráfico em execução** pode ler e alterar a área de
transferência em segundo plano, inclusive senhas copiadas. A variável não vale só para o applet.

O histórico também guarda o que for copiado. Usar o modo privado ou limpar o histórico ao lidar com dados
sensíveis. Por causa disso, o `install.sh` **não** ativa a variável: é um passo manual e consciente.

## Instalação

```bash
flatpak install --user cosmic io.github.cosmic_utils.cosmic-ext-applet-clipboard-manager
```

Adicionar ao dock: no arquivo `~/.config/cosmic/com.system76.CosmicPanel.Dock/v1/plugins_wings`, incluir o id do
applet na primeira lista (aqui, antes do ícone de áudio). Fazer backup antes. Cópia de referência em
`configs/cosmic/com.system76.CosmicPanel.Dock/v1/plugins_wings`. O painel recarrega sozinho.

## Ativação (opcional, ver o aviso acima)

```bash
echo 'export COSMIC_DATA_CONTROL_ENABLED=1' | sudo tee /etc/profile.d/cosmic-data-control.sh
```

A variável só é lida quando o COSMIC inicia: encerrar a sessão e entrar de novo (se não bastar, reiniciar). Este
método não está documentado no README do projeto.

Conferir se o compositor recebeu a variável:

```bash
tr '\0' '\n' < /proc/$(pgrep -x cosmic-comp | head -1)/environ | grep COSMIC_DATA
```

## Estado em 30/11/2026

- Applet instalado, no dock e em execução.
- Arquivo em `/etc/profile.d/` criado; novo login ainda não feito, então a captura **não foi testada**.
- Suporte a imagem: o binário traz `image/png` e outros tipos; falta testar na prática.
- Atalho de teclado: `Super+V` está livre, mas não foi encontrado comando para abrir o applet por atalho.

Sem a variável, o applet não captura nada (mensagem do programa: *The data control protocol is not active*).

## Desfazer

```bash
sudo rm /etc/profile.d/cosmic-data-control.sh   # depois, novo login
flatpak uninstall --user io.github.cosmic_utils.cosmic-ext-applet-clipboard-manager
```

E remover o id do applet de `plugins_wings` (ou restaurar o backup `plugins_wings.bak-20261130`).
