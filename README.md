# Biblioteca Digital

Projeto web inspirado no protótipo `Protótipo Site Acervo`, com nome atualizado para **Biblioteca Digital**.

## Tecnologias

- **HTML**: estrutura base (`index.html`).
- **CSS**: identidade visual responsiva (`src/styles.css`).
- **JavaScript**: chamadas à API e lógica de interface (`src/api.js`).
- **JSX + React.js**: páginas e componentes (`src/App.jsx`).
- **Python + FastAPI**: backend REST (`backend/main.py`).
- **Firebase Admin SDK / Firestore**: cadastro e consulta dos trabalhos.
- **Firebase Storage**: armazenamento dos PDFs.

## O que o site oferece

- Página inicial com pesquisa por título, autor e orientador.
- Filtros por ano.
- Botão **Visualizar** em cada trabalho.
- Página individual do TCC com visualizador de PDF e botão **Baixar TCC**.
- Área administrativa para cadastrar e excluir trabalhos.
- Layout adaptado para celular e computador.

> Os seis registros do protótipo original eram dados demonstrativos. Eles não incluem os PDFs reais. Cadastre os documentos verdadeiros pela área administrativa.

## 1. Pré-requisitos

Instale:
- Node.js 18 ou superior.
- Python 3.10 ou superior.
- Um projeto no Firebase com Firestore Database e Storage habilitados.

## 2. Configurar o Firebase

1. Abra o [Firebase Console](https://console.firebase.google.com/).
2. Crie ou selecione seu projeto.
3. Ative o **Cloud Firestore** (modo de produção).
4. Ative o **Firebase Storage**.
5. Em Configurações do projeto > Contas de serviço, gere uma chave privada para o Firebase Admin SDK.
6. Salve o JSON dentro da pasta `backend/` com o nome `serviceAccountKey.json`.
7. Nunca publique essa chave nem a envie para o GitHub.
8. Copie o nome do bucket de Storage.

## 3. Iniciar o backend Python

No terminal, dentro da pasta `backend`:

```bash
python -m venv .venv
```

Windows:
```bash
.venv\\Scripts\\activate
```

Linux/macOS:
```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e ajuste:
- `GOOGLE_APPLICATION_CREDENTIALS=./serviceAccountKey.json`
- `FIREBASE_STORAGE_BUCKET=nome-do-seu-bucket`
- `ADMIN_TOKEN=crie-um-token-secreto-longo`
- `CORS_ORIGINS=http://localhost:5173`

Inicie:

```bash
uvicorn main:app --reload --port 8000
```

Teste em `http://localhost:8000/api/health`.

## 4. Iniciar o frontend React

Em outro terminal, na raiz do projeto:

```bash
npm install
```

Copie `.env.example` para `.env` e confira `VITE_API_URL=http://localhost:8000`.

Inicie:

```bash
npm run dev
```

Abra `http://localhost:5173`.

## 5. Cadastrar TCC

1. Acesse `http://localhost:5173/admin`.
2. Informe o mesmo `ADMIN_TOKEN` configurado no backend.
3. Preencha os dados do TCC.
4. Selecione o PDF.
5. Clique em **Salvar trabalho**.

O documento será enviado ao Firebase Storage e os metadados serão gravados na coleção `trabalhos` do Firestore. O botão **Visualizar** abre a página individual e o botão **Baixar TCC** oferece o arquivo.

## Estrutura

```text
biblioteca-digital/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
├── src/
│   ├── App.jsx
│   ├── api.js
│   ├── main.jsx
│   └── styles.css
├── index.html
├── package.json
├── vite.config.js
├── .env.example
└── README.md
```

## Segurança antes de publicar

- Não envie `serviceAccountKey.json` nem arquivos `.env` para repositórios públicos.
- Use HTTPS na hospedagem.
- Restrinja CORS ao domínio real do site.
- Use um token administrativo forte e mantenha-o somente no servidor.
- Para um ambiente institucional de produção, substitua o token compartilhado por autenticação individual (Firebase Authentication) e regras de acesso revisadas.
- A URL assinada do PDF expira em 10 anos; implemente renovação caso o acervo precise permanecer disponível por mais tempo.

## Observação sobre o protótipo

O HTML enviado continha uma página pública, uma listagem administrativa e um formulário de cadastro com registros de exemplo. Este projeto reproduz a estrutura visual e o fluxo principal, mas organiza o código em arquivos próprios de React, CSS, JavaScript e Python para facilitar manutenção e publicação.
