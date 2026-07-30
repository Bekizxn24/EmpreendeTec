from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

import json
import os
from datetime import datetime


app = Flask(__name__)

app.secret_key = "empreendetec-chave-secreta"


UPLOAD_FOLDER = "static/uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


USUARIOS = "usuarios.json"

PRODUTOS = "produtos.json"



# ===============================
# FUNÇÕES DE ARQUIVO JSON
# ===============================


def ler_json(nome):

    if not os.path.exists(nome):

        with open(nome, "w", encoding="utf-8") as arquivo:
            json.dump([], arquivo)


    with open(nome, "r", encoding="utf-8") as arquivo:

        return json.load(arquivo)



def salvar_json(nome, dados):

    with open(nome, "w", encoding="utf-8") as arquivo:

        json.dump(
            dados,
            arquivo,
            indent=4,
            ensure_ascii=False
        )



# ===============================
# USUÁRIO LOGADO
# ===============================


def usuario_atual():

    if "usuario" in session:

        usuarios = ler_json(USUARIOS)


        for usuario in usuarios:

            if usuario["usuario"] == session["usuario"]:

                return usuario


    return None



def esta_logado():

    return "usuario" in session



# ===============================
# HOME
# ===============================


@app.route("/")
def inicio():

    produtos = ler_json(PRODUTOS)


    produtos = produtos[::-1]


    return render_template(
        "index.html",
        produtos=produtos[:6],
        usuario=usuario_atual()
    )

# ===============================
# CADASTRO DE VENDEDOR
# ===============================


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():


    if request.method == "POST":


        nome = request.form["nome"]

        turma = request.form["turma"]

        email = request.form["email"]

        telefone = request.form["telefone"]

        loja = request.form["loja"]

        usuario = request.form["usuario"]

        senha = request.form["senha"]

        confirmar = request.form["confirmar"]



        usuarios = ler_json(USUARIOS)



        # verifica usuário existente

        for u in usuarios:

            if u["usuario"] == usuario:

                flash(
                    "Esse usuário já existe!",
                    "danger"
                )

                return redirect(
                    url_for("cadastro")
                )



        # confirma senha

        if senha != confirmar:

            flash(
                "As senhas não coincidem!",
                "danger"
            )

            return redirect(
                url_for("cadastro")
            )



        novo_usuario = {


            "id": len(usuarios) + 1,


            "nome": nome,

            "turma": turma,

            "email": email,

            "telefone": telefone,

            "loja": loja,


            "usuario": usuario,


            "senha":

            generate_password_hash(senha)

        }



        usuarios.append(novo_usuario)


        salvar_json(
            USUARIOS,
            usuarios
        )


        flash(
            "Cadastro realizado com sucesso!",
            "success"
        )


        return redirect(
            url_for("login")
        )



    return render_template(
        "cadastro.html"
    )




# ===============================
# LOGIN
# ===============================


@app.route("/login", methods=["GET", "POST"])
def login():


    if request.method == "POST":


        usuario = request.form["usuario"]

        senha = request.form["senha"]



        usuarios = ler_json(
            USUARIOS
        )



        for u in usuarios:



            if u["usuario"] == usuario:



                if check_password_hash(
                    u["senha"],
                    senha
                ):



                    session["usuario"] = usuario



                    flash(
                        "Login realizado!",
                        "success"
                    )


                    return redirect(
                        url_for("painel")
                    )



        flash(
            "Usuário ou senha incorretos!",
            "danger"
        )


    return render_template(
        "login.html"
    )




# ===============================
# LOGOUT
# ===============================


@app.route("/logout")
def logout():


    session.clear()


    flash(
        "Você saiu da conta.",
        "info"
    )


    return redirect(
        url_for("inicio")
    )




# ===============================
# PAINEL DO VENDEDOR
# ===============================


@app.route("/painel")
def painel():


    if not esta_logado():

        flash(
            "Faça login para acessar.",
            "warning"
        )

        return redirect(
            url_for("login")
        )



    usuario = usuario_atual()


    produtos = ler_json(
        PRODUTOS
    )



    meus_produtos = []



    for produto in produtos:


        if produto["vendedor"] == usuario["usuario"]:

            meus_produtos.append(produto)



    return render_template(

        "painel.html",

        usuario=usuario,

        produtos=meus_produtos

    )

# ===============================
# CADASTRAR PRODUTO
# ===============================


@app.route("/cadastrar-produto", methods=["GET", "POST"])
def cadastrar_produto():


    if not esta_logado():

        flash(
            "Faça login primeiro.",
            "warning"
        )

        return redirect(
            url_for("login")
        )



    if request.method == "POST":


        produtos = ler_json(
            PRODUTOS
        )


        usuario = usuario_atual()



        nome = request.form["nome"]

        categoria = request.form["categoria"]

        descricao = request.form["descricao"]

        preco = request.form["preco"]

        quantidade = request.form["quantidade"]



        imagem = "produto.png"



        # upload da imagem

        if "imagem" in request.files:


            arquivo = request.files["imagem"]



            if arquivo.filename != "":


                nome_imagem = secure_filename(
                    arquivo.filename
                )


                caminho = os.path.join(

                    app.config["UPLOAD_FOLDER"],

                    nome_imagem

                )


                arquivo.save(caminho)


                imagem = nome_imagem




        novo_produto = {


            "id":

            len(produtos) + 1,


            "nome":

            nome,


            "categoria":

            categoria,


            "descricao":

            descricao,


            "preco":

            preco,


            "quantidade":

            quantidade,


            "imagem":

            imagem,


            "vendedor":

            usuario["usuario"],


            "nome_vendedor":

            usuario["nome"],


            "turma":

            usuario["turma"],


            "telefone":

            usuario["telefone"],


            "visualizacoes":

            0,


            "data":

            datetime.now().strftime(
                "%d/%m/%Y"
            )


        }



        produtos.append(
            novo_produto
        )


        salvar_json(
            PRODUTOS,
            produtos
        )



        flash(
            "Produto publicado!",
            "success"
        )


        return redirect(
            url_for("painel")
        )



    return render_template(
        "cadastrar_produto.html"
    )





# ===============================
# LISTAR PRODUTOS
# ===============================


@app.route("/produtos")
def produtos():


    produtos = ler_json(
        PRODUTOS
    )


    pesquisa = request.args.get(
        "pesquisa",
        ""
    ).lower()



    categoria = request.args.get(
        "categoria",
        ""
    )



    if pesquisa:


        produtos = [

            p for p in produtos

            if pesquisa in
            p["nome"].lower()

        ]



    if categoria:


        produtos = [

            p for p in produtos

            if p["categoria"] == categoria

        ]



    return render_template(

        "produtos.html",

        produtos=produtos,

        usuario=usuario_atual()

    )





# ===============================
# DETALHES DO PRODUTO
# ===============================


@app.route("/produto/<int:id>")
def detalhes_produto(id):


    produtos = ler_json(
        PRODUTOS
    )


    for produto in produtos:



        if produto["id"] == id:



            produto["visualizacoes"] += 1



            salvar_json(

                PRODUTOS,

                produtos

            )



            return render_template(

                "produto.html",

                produto=produto,

                usuario=usuario_atual()

            )



    flash(
        "Produto não encontrado.",
        "danger"
    )


    return redirect(
        url_for("produtos")
    )

# ===============================
# EDITAR PRODUTO
# ===============================


@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar_produto(id):


    if not esta_logado():

        return redirect(
            url_for("login")
        )


    produtos = ler_json(
        PRODUTOS
    )


    usuario = usuario_atual()



    for produto in produtos:



        if produto["id"] == id:



            if produto["vendedor"] != usuario["usuario"]:

                flash(
                    "Você não pode editar esse produto.",
                    "danger"
                )

                return redirect(
                    url_for("painel")
                )



            if request.method == "POST":



                produto["nome"] = request.form["nome"]

                produto["categoria"] = request.form["categoria"]

                produto["descricao"] = request.form["descricao"]

                produto["preco"] = request.form["preco"]

                produto["quantidade"] = request.form["quantidade"]



                salvar_json(
                    PRODUTOS,
                    produtos
                )


                flash(
                    "Produto atualizado!",
                    "success"
                )


                return redirect(
                    url_for("painel")
                )



            return render_template(

                "editar_produto.html",

                produto=produto

            )



    return redirect(
        url_for("painel")
    )





# ===============================
# EXCLUIR PRODUTO
# ===============================


@app.route("/excluir/<int:id>")
def excluir_produto(id):


    if not esta_logado():

        return redirect(
            url_for("login")
        )



    produtos = ler_json(
        PRODUTOS
    )


    usuario = usuario_atual()



    novos = []



    for produto in produtos:



        if produto["id"] == id:



            if produto["vendedor"] == usuario["usuario"]:

                continue



        novos.append(produto)



    salvar_json(
        PRODUTOS,
        novos
    )


    flash(
        "Produto excluído!",
        "success"
    )


    return redirect(
        url_for("painel")
    )





# ===============================
# PERFIL DO VENDEDOR
# ===============================


@app.route("/perfil/<usuario>")
def perfil(usuario):


    usuarios = ler_json(
        USUARIOS
    )


    vendedor = None



    for u in usuarios:


        if u["usuario"] == usuario:

            vendedor = u



    produtos = ler_json(
        PRODUTOS
    )



    produtos_vendedor = [

        p for p in produtos

        if p["vendedor"] == usuario

    ]



    return render_template(

        "perfil.html",

        vendedor=vendedor,

        produtos=produtos_vendedor

    )





# ===============================
# SOBRE
# ===============================


@app.route("/sobre")
def sobre():


    return render_template(
        "sobre.html"
    )





# ===============================
# ERRO 404
# ===============================


@app.errorhandler(404)
def pagina_nao_encontrada(e):


    return render_template(
        "404.html"
    ),404





# ===============================
# EXECUTAR SISTEMA
# ===============================


if __name__ == "__main__":


    if not os.path.exists(
        UPLOAD_FOLDER
    ):

        os.makedirs(
            UPLOAD_FOLDER
        )


    app.run(
        debug=True
    )