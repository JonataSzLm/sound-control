# Sound Control

Roda na bandeja do Windows e avisa (mensagem no canto inferior direito + beep curto) quando o volume da sua voz
passa do limite definido para o horário atual. Espera mínima de 60 s entre avisos (configurável).

## Uso

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
iniciar.bat            # abre a janela; use "iniciar.bat --minimized" para iniciar só na bandeja
```

- **Horários**: cada um tem dias, início/fim (pode virar a meia-noite) e volume máximo.
- **Bandeja**: clique abre a configuração; "Monitorar agora" liga o monitoramento fora dos horários
  (usa o limite do horário ativo, ou o limite padrão de 70%).
- **Testar**: na janela, "Testar" usa o limite do horário selecionado (aviso a cada 4 s só durante o teste).
- **Aba Alarme**: escolha um áudio do computador (ou o beep padrão), o volume, o dispositivo de saída que emite o aviso
  e personalize o título e a mensagem (use `{nivel}` e `{limite}` no texto).
- Fechar a janela mantém o programa na bandeja; "Sair" encerra.
- Configuração em `%APPDATA%\SoundControl\config.json`.

A escala de volume é relativa: 0% = -60 dBFS, 100% = -10 dBFS. Ajuste o limite com o teste, pois cada microfone tem
sensibilidade diferente.
