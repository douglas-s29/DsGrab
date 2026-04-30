# DsGrab

Perfeito — agora o projeto foi ajustado para uma visão **comercial**:

✅ O cliente **não precisa instalar nada por fora** (nem Tesseract manualmente).  
✅ Tudo vem dentro do instalador do próprio DsGrab.  

## Proposta de produto comercial

O instalador do DsGrab deve entregar:

- Executável principal do app;
- Runtime OCR já embarcado (`runtime/tesseract/`);
- Configuração inicial com hotkey padrão `F9`;
- Fluxo pronto para uso: instalar > abrir > capturar > colar com `CTRL+V`.

## Como funciona para o usuário final

1. Instala o DsGrab (setup `.exe`);
2. Abre o app;
3. Pressiona `F9` (ou tecla configurada);
4. Seleciona a área da tela;
5. Texto é reconhecido e copiado automaticamente para colagem.

## Estrutura esperada no pacote final

- `DsGrab.exe`
- `runtime/tesseract/tesseract.exe`
- `runtime/tesseract/tessdata/por.traineddata`
- `runtime/tesseract/tessdata/eng.traineddata`

> Assim você entrega um produto "instalou e funcionou", sem dependências externas para o cliente.

## Desenvolvimento local

Para rodar em modo dev (sem empacotamento):

```bash
pip install -r requirements.txt
python dsgrab.py
```

## Build para instalador

O caminho comercial recomendado:

1. Gerar executável único com PyInstaller (incluindo a pasta `runtime/`);
2. Criar setup com Inno Setup ou NSIS;
3. Assinar digitalmente o instalador (código-signing) para melhor confiança do usuário.
