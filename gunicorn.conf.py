# configuração do gunicorn
bind = "0.0.0.0:5000"
workers = 2
accesslog = "-"


def post_request(worker, req, environ, resp):
    # o app não reconecta no postgres se a conexão cair. Em caso de 5xx
    # o worker sai e o gunicorn sobe outro, que abre uma conexão nova.
    if str(resp.status).startswith("5"):
        worker.log.warning("erro 5xx, reiniciando worker")
        worker.alive = False
