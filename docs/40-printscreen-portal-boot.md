# COSMIC: Print Screen não faz nada depois do boot

## Sintoma

A tecla Print Screen não abre a captura de tela. Nenhuma mensagem aparece. Visto em 03/12/2026, logo após um
reinício (Pop!_OS 24.04, COSMIC, teclado Keychron K5 Max no receptor Keychron Link).

## Diagnóstico

1. **A tecla está certa.** Lendo `/dev/input/event*` (usuário no grupo `input`), a tecla envia `KEY_SYSRQ`.
   O atalho padrão do COSMIC (`Print` → `System(Screenshot)`) continua ativo e o COSMIC chama o
   `cosmic-screenshot`.
2. **O programa é que falha:**

   ```text
   $ cosmic-screenshot --interactive=false --notify=false -s /tmp
   thread 'main' panicked at src/main.rs:76:10:
   failed to send screenshot request: PortalNotFound(OwnedInterfaceName("org.freedesktop.portal.Screenshot"))
   ```

3. **O journal do boot mostra a causa:**

   ```text
   $ journalctl --user -b -u xdg-desktop-portal -u xdg-desktop-portal-gtk
   xdg-desktop-portal-gtk: cannot open display:
   xdg-desktop-portal-gtk.service: Failed with result 'exit-code'.
   ```

## Causa

O `xdg-desktop-portal` subiu antes de a tela estar disponível para os serviços de usuário. O backend GTK falhou
várias vezes (`Start request repeated too quickly`) e o portal ficou no ar sem a interface `Screenshot`.

## Correção

```bash
systemctl --user reset-failed xdg-desktop-portal-gtk
systemctl --user restart xdg-desktop-portal
```

Conferir, sem abrir a interface:

```bash
cosmic-screenshot --interactive=false --notify=false -s /tmp
```

Nenhum arquivo de configuração foi alterado.

## Se repetir

Até agora é um caso só, então não há automação. Se voltar a acontecer em outro boot, o próximo passo é um
ajuste no systemd de usuário para o portal iniciar só depois de `WAYLAND_DISPLAY` estar no ambiente.
