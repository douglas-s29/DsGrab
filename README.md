# DsGrab

DsGrab é um app para desktop que roda em background e permite:

- capturar uma área da tela com uma tecla de atalho (padrão `F9`);
- reconhecer automaticamente o texto da área capturada (OCR);
- copiar o texto para a área de transferência para colar com `CTRL+V` em qualquer lugar.

## Recursos implementados

- Hotkey global configurável via interface.
- Seleção de área estilo recorte (overlay fullscreen sem bordas).
- Suporte a múltiplas telas (quando o backend do Pillow permitir `all_screens=True` no Windows).
- OCR automático com Tesseract.
- Persistência de configuração em `config.json`.
- Janela simples de configuração (front-end), com execução em background.

## Requisitos

- Python 3.10+
- Tesseract OCR instalado no sistema e disponível no PATH.

Dependências Python:

```bash
pip install -r requirements.txt
```

## Executar

```bash
python dsgrab.py
```

Ao abrir:

1. Clique em **Alterar atalho**.
2. Pressione a tecla desejada (ex.: `F10`, `PrintScreen`, etc.).
3. Minimize ou feche a janela (o listener continua rodando no processo).
4. Use o atalho para abrir a seleção de captura.
5. Após soltar o mouse, o texto detectado é copiado automaticamente.

## Observações

- A qualidade do OCR depende da qualidade da imagem capturada.
- Se não houver texto detectável, nenhuma cópia será feita.
- Para sair completamente, encerre o processo Python.
