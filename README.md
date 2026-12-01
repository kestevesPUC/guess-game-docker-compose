# Guess Game com Docker Compose

Estrutura em containers para o jogo de adivinhação (https://github.com/fams/guess_game). Não mexi no código do Flask nem do React, só adicionei os arquivos de infraestrutura.

## Como rodar

Precisa de Docker e Docker Compose v2.

```bash
git clone <url-deste-repositorio>
cd guess_game
docker compose up -d --build
docker compose ps
```

Quando todos os containers estiverem healthy, abra **http://localhost** (porta 80). Se a 80 estiver ocupada no seu computador, rode com `HTTP_PORT=8080 docker compose up -d --build` e use http://localhost:8080.

No jogo, crie uma senha em Maker, guarde o game_id e tente adivinhar em Breaker.

Alguns comandos úteis:

```bash
docker compose logs -f backend
docker compose up -d --scale backend=5
docker compose down
docker compose down -v
```

O `down -v` apaga também o volume do banco.

## Como funciona

```
Navegador -> nginx (porta 80) -> backend x3 (Flask/gunicorn) -> postgres (volume pgdata)
```

- `docker-compose.yml`: define os três serviços (db, backend e frontend).
- `Dockerfile.backend`: imagem do Flask em Python 3.12, rodando com gunicorn.
- `Dockerfile.frontend`: faz o build do React com Node 18 e copia o resultado para uma imagem do NGINX.
- `nginx/default.conf`: serve o React e faz o proxy reverso das chamadas `/api` para o backend.
- `gunicorn.conf.py`: configuração do gunicorn (explicada mais abaixo).
- `.env`: versões das imagens, senha do banco, porta publicada e número de réplicas.

## Escolhas de design

**Frontend e API na mesma origem.** O React lê a variável `REACT_APP_BACKEND_URL` na hora do build. Eu defini como `/api`, então o navegador só conversa com o NGINX, que tira o prefixo e repassa para o backend. Assim não precisa expor o backend nem se preocupar com CORS.

**Balanceamento.** O backend sobe com 3 réplicas (`BACKEND_REPLICAS`). O DNS do Docker devolve o IP de todas elas para o nome `backend`, e o NGINX distribui em round-robin. Usei `resolver 127.0.0.11 valid=5s` e `proxy_pass` com variável para o NGINX resolver o nome de novo a cada 5 segundos. Com isso, uma réplica que reinicia com IP novo volta para o balanceamento sem precisar recarregar o NGINX. O `proxy_next_upstream` tenta outra réplica se uma falhar.

**Redes.** São duas: `backend-net` (db e backend) e `frontend-net` (nginx e backend). O banco não fica na mesma rede do NGINX e não publica porta no host. A única porta exposta é a do NGINX.

**Volume.** O Postgres grava em um volume nomeado (`pgdata`), então os dados continuam depois de `docker compose down` ou de recriar os containers.

**Reinício e healthchecks.** Todos os serviços usam `restart: always`. Db, backend e nginx têm healthcheck, e o backend só inicia depois que o banco estiver healthy.

**Reconexão com o banco.** O app abre uma única conexão com o Postgres quando sobe e não reconecta se ela cair. Sem tratamento, se o banco reiniciasse o backend ficaria devolvendo erro 500 até alguém reiniciá-lo. Como não podia alterar o código, o `gunicorn.conf.py` recicla o worker quando uma resposta é 5xx, e o worker novo abre uma conexão nova. Se o banco ainda estiver fora, o worker não sobe, o container encerra e o `restart: always` tenta de novo.

**Versões.** Python 3.12 e Node 18.17.0, como pede o enunciado.

## Como atualizar

As versões estão todas no `.env`. Basta trocar o valor e rodar `docker compose up -d --build`, que só recria o que mudou.

| Componente | Variável | Exemplo |
|---|---|---|
| Postgres | `POSTGRES_VERSION` | `16-alpine` para `17-alpine` |
| Backend (Python) | `PYTHON_VERSION` | `3.12` para `3.13` |
| Frontend (build Node) | `NODE_VERSION` | `18.17.0` para `20.11.0` |
| NGINX | `NGINX_VERSION` | `1.27-alpine` para `1.28-alpine` |

Por exemplo, para atualizar só o NGINX:

```bash
sed -i 's/^NGINX_VERSION=.*/NGINX_VERSION=1.28-alpine/' .env
docker compose up -d --build frontend
```

Para publicar uma nova versão do código do backend, `docker compose up -d --build backend` recria as réplicas. Atenção: trocar a versão major do Postgres (por exemplo 16 para 17) exige migrar os dados com `pg_dump` e `pg_restore`. Versões minor trocam direto.

## O que testei

- Matei o processo principal de um backend (`docker exec <container> kill -TERM 1`). Ele reiniciou sozinho e as requisições continuaram funcionando pelas outras réplicas.
- Derrubei o Postgres. Ele reiniciou, o backend voltou a responder depois de algumas requisições com erro, e os jogos criados antes continuaram lá.
- Rodei `docker compose down` e `up` de novo, e os jogos continuaram disponíveis.

Para simular falha, use o `kill` dentro do container como acima. `docker kill` e `docker stop` contam como parada manual e o Docker não reinicia o container nesse caso.

# Documentação original do jogo

# Jogo de Adivinhação com Flask

Este é um simples jogo de adivinhação desenvolvido utilizando o framework Flask. O jogador deve adivinhar uma senha criada aleatoriamente, e o sistema fornecerá feedback sobre o número de letras corretas e suas respectivas posições.

## Funcionalidades

- Criação de um novo jogo com uma senha fornecida pelo usuário.
- Adivinhe a senha e receba feedback se as letras estão corretas e/ou em posições corretas.
- As senhas são armazenadas  utilizando base64.
- As adivinhações incorretas retornam uma mensagem com dicas.
  
## Requisitos

- Python 3.8+ - 3.12
- Flask
- Um banco de dados local (ou um mecanismo de armazenamento configurado em `current_app.db`)
- node 18.17.0

## Instalação

1. Clone o repositório:

   ```bash
   git clone https://github.com/fams/guess_game.git
   cd guess-game
   ```

2. Crie um ambiente virtual e ative-o:

   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate  # Windows
   ```

3. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

4. Configure o banco de dados com as variáveis de ambiente no arquivo start-backend.sh
    1. Para sqlite

        ```bash
            export FLASK_APP="run.py"
            export FLASK_DB_TYPE="sqlite"            # Use SQLITE
            export FLASK_DB_PATH="caminho/db.sqlite" # caminho do banco
        ```

    2. Para Postgres

        ```bash
            export FLASK_APP="run.py"
            export FLASK_DB_TYPE="postgres"       # Use postgres
            export FLASK_DB_USER="postgres"       # Usuário do banco
            export FLASK_DB_NAME="postgres"       # Nome do Banco
            export FLASK_DB_PASSWORD="secretpass" # Senha do banco
            export FLASK_DB_HOST="localhost"      # Hostname
            export FLASK_DB_PORT="5432"           # Porta
        ```

    3. Para DynamoDB

        ```bash
        export FLASK_APP="run.py"
        export FLASK_DB_TYPE="dynamodb"       # Use postgres
        export AWS_DEFAULT_REGION="us-east-1" # AWS region
        export AWS_ACCESS_KEY_ID="FAKEACCESSKEY123456" 
        export AWS_SECRET_ACCESS_KEY="FakeSecretAccessKey987654321"
        export AWS_SESSION_TOKEN="FakeSessionTokenABCDEFGHIJKLMNOPQRSTUVXYZ1234567890"
        ```

5. Execute o backend

   ```bash
   ./start-backend.sh &
   ```

6. Cuidado! verifique se o seu linux está lendo o arquivo .sh com fim de linha do windows CRLF. Para verificar utilize o vim -b start-backend.sh

## Frontend
No diretorio de frontend

1. Instale o node com o nvm. Se não tiver o nvm instalado, siga o [tutorial](https://github.com/nvm-sh/nvm?tab=readme-ov-file#installing-and-updating)

    ```bash
    nvm install 18.17.0
    nvm use 18.17.0
    # Habilite o yarn
    corepack enable
    ```

2. Instale as dependências do node com o npm:

    ```bash
    npm install
    ```

3. Exporte a url onde está executando o backend e execute o backend.

   ```bash
    export REACT_APP_BACKEND_URL=http://localhost:5000
    yarn start
   ```

## Como Jogar

### 1. Criar um novo jogo

Acesse a url do frontend http://localhost:3000

Digite uma frase secreta

Envie

Salve o game-id


### 2. Adivinhar a senha

Acesse a url do frontend http://localhost:3000

Vá para o endponint breaker

entre com o game_id que foi gerado pelo Creator

Tente adivinhar

## Estrutura do Código

### Rotas:

- **`/create`**: Cria um novo jogo. Armazena a senha codificada em base64 e retorna um `game_id`.
- **`/guess/<game_id>`**: Permite ao usuário adivinhar a senha. Compara a adivinhação com a senha armazenada e retorna o resultado.

### Classes Importantes:

- **`Guess`**: Classe responsável por gerenciar a lógica de comparação entre a senha e a tentativa do jogador.
- **`WrongAttempt`**: Exceção personalizada que é levantada quando a tentativa está incorreta.



## Melhorias Futuras

- Implementar autenticação de usuário para salvar e carregar jogos.
- Adicionar limite de tentativas.
- Melhorar a interface de feedback para as tentativas de adivinhação.

## Licença

Este projeto está licenciado sob a [MIT License](LICENSE).

