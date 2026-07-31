from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from pathlib import Path
import json
import os
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
USERS_FILE = BASE_DIR / 'usuarios.json'
PRODUCTS_FILE = BASE_DIR / 'produtos.json'
UPLOAD_FOLDER = BASE_DIR / 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.secret_key = 'empreendetec_secret_key'
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
UPLOAD_FOLDER.mkdir(exist_ok=True)


def load_data(path):
    path = Path(path)
    if not path.exists() or path.stat().st_size == 0:
        return []
    try:
        with path.open('r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def save_data(path, data):
    with Path(path).open('w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    for user in load_data(USERS_FILE):
        if user.get('id') == user_id:
            return user
    return None


def get_user_by_username(username):
    normalized = (username or '').strip().lower()
    for user in load_data(USERS_FILE):
        if (user.get('usuario') or '').strip().lower() == normalized:
            return user
    return None


def get_user_by_login(login_or_email):
    normalized = (login_or_email or '').strip().lower()
    for user in load_data(USERS_FILE):
        if (user.get('usuario') or '').strip().lower() == normalized:
            return user
        if (user.get('email') or '').strip().lower() == normalized:
            return user
    return None


def save_user(user):
    users = load_data(USERS_FILE)
    for index, item in enumerate(users):
        if item.get('id') == user.get('id'):
            users[index] = user
            save_data(USERS_FILE, users)
            return
    users.append(user)
    save_data(USERS_FILE, users)


def get_user_by_id(user_id):
    for user in load_data(USERS_FILE):
        if user.get('id') == user_id:
            return user
    return None


def get_product_by_id(product_id):
    for product in load_data(PRODUCTS_FILE):
        if product.get('id') == product_id:
            return product
    return None


def get_products():
    return load_data(PRODUCTS_FILE)


def save_products(products):
    save_data(PRODUCTS_FILE, products)


def update_product_status(product):
    if int(product.get('quantidade', 0)) <= 0:
        product['status'] = 'Esgotado'
    else:
        product['status'] = 'Disponível'
    return product


def next_id(items):
    if not items:
        return 1
    return max(item.get('id', 0) for item in items) + 1


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not get_current_user():
            flash('Faça login para acessar essa página.', 'warning')
            return redirect(url_for('login'))
        return fn(*args, **kwargs)

    return wrapper


@app.route('/')
def index():
    products = [p for p in get_products() if p.get('status') == 'Disponível']
    categories = sorted({p.get('categoria', '') for p in products if p.get('categoria')})
    featured = products[:6]
    return render_template('index.html', products=products, categories=categories, featured=featured)


@app.route('/produtos')
def produtos():
    products = get_products()
    query = request.args.get('q', '').strip().lower()
    categoria = request.args.get('categoria', '').strip()
    min_price = request.args.get('min_price', '').strip()
    max_price = request.args.get('max_price', '').strip()

    if query:
        products = [p for p in products if query in p.get('nome', '').lower() or query in p.get('descricao', '').lower()]
    if categoria:
        products = [p for p in products if p.get('categoria') == categoria]
    if min_price.isdigit():
        products = [p for p in products if float(p.get('preco', 0)) >= float(min_price)]
    if max_price.isdigit():
        products = [p for p in products if float(p.get('preco', 0)) <= float(max_price)]

    categories = sorted({p.get('categoria', '') for p in get_products() if p.get('categoria')})
    return render_template('produtos.html', products=products, categories=categories, filters={
        'q': query,
        'categoria': categoria,
        'min_price': min_price,
        'max_price': max_price,
    })


@app.route('/produto/<int:produto_id>')
def produto(produto_id):
    product = get_product_by_id(produto_id)
    if not product:
        return render_template('404.html'), 404
    product['views'] = int(product.get('views', 0)) + 1
    all_products = get_products()
    for index, item in enumerate(all_products):
        if item.get('id') == produto_id:
            all_products[index] = product
            break
    save_products(all_products)

    seller = get_user_by_id(product.get('usuario_id'))
    return render_template('produto.html', product=product, seller=seller)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if get_current_user():
        return redirect(url_for('painel'))

    if request.method == 'POST':
        usuario = request.form.get('usuario', '').strip()
        senha = request.form.get('senha', '').strip()
        user = get_user_by_login(usuario)

        if not user:
            flash('Usuário ou senha inválidos.', 'danger')
            return redirect(url_for('login'))

        stored_password = user.get('senha', '')
        valid_password = False

        try:
            valid_password = check_password_hash(stored_password, senha)
        except (ValueError, TypeError):
            valid_password = stored_password == senha

        if not valid_password:
            flash('Usuário ou senha inválidos.', 'danger')
            return redirect(url_for('login'))

        if ':' not in stored_password:
            users = load_data(USERS_FILE)
            for index, item in enumerate(users):
                if item.get('id') == user['id']:
                    users[index]['senha'] = generate_password_hash(senha)
                    save_data(USERS_FILE, users)
                    break

        session['user_id'] = user['id']
        flash(f'Olá, {user.get("nome")}! Bem-vindo ao painel.', 'success')
        return redirect(url_for('painel'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logout realizado com sucesso.', 'success')
    return redirect(url_for('login'))


@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if get_current_user():
        return redirect(url_for('painel'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        turma = request.form.get('turma', '').strip()
        email = request.form.get('email', '').strip()
        telefone = request.form.get('telefone', '').strip()
        usuario = request.form.get('usuario', '').strip()
        senha = request.form.get('senha', '').strip()
        confirmar_senha = request.form.get('confirmar_senha', '').strip()
        loja = request.form.get('loja', '').strip()
        foto_file = request.files.get('foto')

        if not all([nome, turma, email, telefone, usuario, senha, confirmar_senha]):
            flash('Preencha todos os campos obrigatórios.', 'warning')
            return redirect(url_for('cadastro'))

        if senha != confirmar_senha:
            flash('As senhas não coincidem.', 'warning')
            return redirect(url_for('cadastro'))

        if get_user_by_username(usuario):
            flash('Já existe um usuário com esse login.', 'warning')
            return redirect(url_for('cadastro'))

        users = load_data(USERS_FILE)
        user_id = next_id(users)
        profile_image = ''

        if foto_file and foto_file.filename and allowed_file(foto_file.filename):
            filename = secure_filename(f'{user_id}_{foto_file.filename}')
            foto_file.save(UPLOAD_FOLDER / filename)
            profile_image = filename

        users.append({
            'id': user_id,
            'nome': nome,
            'turma': turma,
            'email': email,
            'telefone': telefone,
            'usuario': usuario,
            'senha': generate_password_hash(senha, method='pbkdf2:sha256'),
            'foto': profile_image,
            'loja': loja,
        })
        save_data(USERS_FILE, users)

        flash('Cadastro realizado com sucesso. Faça login para continuar.', 'success')
        return redirect(url_for('login'))

    return render_template('cadastro.html')


@app.route('/painel')
@login_required
def painel():
    user = get_current_user()
    products = [p for p in get_products() if p.get('usuario_id') == user['id']]
    total_ads = len(products)
    total_views = sum(int(p.get('views', 0)) for p in products)
    sold = sum(1 for p in products if p.get('status') == 'Esgotado')
    return render_template('painel.html', user=user, total_ads=total_ads, total_views=total_views, sold=sold)


@app.route('/perfil')
@login_required
def perfil():
    user = get_current_user()
    products = [p for p in get_products() if p.get('usuario_id') == user['id']]
    total_ads = len(products)
    return render_template('perfil.html', user=user, products=products, total_ads=total_ads)


@app.route('/perfil/editar', methods=['GET', 'POST'])
@login_required
def editar_perfil():
    user = get_current_user()
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        turma = request.form.get('turma', '').strip()
        email = request.form.get('email', '').strip()
        telefone = request.form.get('telefone', '').strip()
        usuario = request.form.get('usuario', '').strip()
        loja = request.form.get('loja', '').strip()
        senha = request.form.get('senha', '').strip()
        confirmar_senha = request.form.get('confirmar_senha', '').strip()
        foto_file = request.files.get('foto')

        if not all([nome, turma, email, telefone, usuario]):
            flash('Preencha todos os campos obrigatórios.', 'warning')
            return redirect(url_for('editar_perfil'))

        if usuario != user['usuario'] and get_user_by_username(usuario):
            flash('Já existe um usuário com esse login.', 'warning')
            return redirect(url_for('editar_perfil'))

        if senha or confirmar_senha:
            if senha != confirmar_senha:
                flash('As senhas não coincidem.', 'warning')
                return redirect(url_for('editar_perfil'))
            user['senha'] = generate_password_hash(senha, method='pbkdf2:sha256')

        if foto_file and foto_file.filename and allowed_file(foto_file.filename):
            filename = secure_filename(f'{user["id"]}_{foto_file.filename}')
            foto_file.save(UPLOAD_FOLDER / filename)
            user['foto'] = filename

        user['nome'] = nome
        user['turma'] = turma
        user['email'] = email
        user['telefone'] = telefone
        user['usuario'] = usuario
        user['loja'] = loja

        save_user(user)
        flash('Perfil atualizado com sucesso.', 'success')
        return redirect(url_for('perfil'))

    return render_template('editar_perfil.html', user=user)


@app.route('/novo_produto', methods=['GET', 'POST'])
@login_required
def novo_produto():
    user = get_current_user()
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        categoria = request.form.get('categoria', '').strip()
        descricao = request.form.get('descricao', '').strip()
        preco = request.form.get('preco', '').strip().replace(',', '.')
        quantidade = request.form.get('quantidade', '').strip()
        pagamento = request.form.get('pagamento', '').strip()
        local_entrega = request.form.get('local_entrega', '').strip()
        whatsapp = request.form.get('whatsapp', '').strip()
        imagem_file = request.files.get('imagem')

        if not all([nome, categoria, descricao, preco, quantidade, pagamento, local_entrega, whatsapp]):
            flash('Preencha todos os campos obrigatórios do produto.', 'warning')
            return redirect(url_for('novo_produto'))

        products = get_products()
        product_id = next_id(products)
        image_name = ''

        if imagem_file and imagem_file.filename and allowed_file(imagem_file.filename):
            filename = secure_filename(f'{product_id}_{imagem_file.filename}')
            imagem_file.save(UPLOAD_FOLDER / filename)
            image_name = filename

        product = {
            'id': product_id,
            'usuario_id': user['id'],
            'nome': nome,
            'categoria': categoria,
            'descricao': descricao,
            'preco': float(preco),
            'quantidade': int(quantidade),
            'pagamento': pagamento,
            'local_entrega': local_entrega,
            'whatsapp': whatsapp,
            'imagem': image_name,
            'views': 0,
            'created_at': datetime.now().strftime('%d/%m/%Y'),
            'status': 'Disponível',
        }
        update_product_status(product)
        products.append(product)
        save_products(products)

        flash('Produto cadastrado com sucesso.', 'success')
        return redirect(url_for('meus_produtos'))

    return render_template('cadastrar_produto.html', user=user)


@app.route('/editar/<int:produto_id>', methods=['GET', 'POST'])
@login_required
def editar(produto_id):
    user = get_current_user()
    products = get_products()
    product = next((p for p in products if p.get('id') == produto_id), None)

    if not product or product.get('usuario_id') != user['id']:
        flash('Produto não encontrado ou acesso negado.', 'danger')
        return redirect(url_for('meus_produtos'))

    if request.method == 'POST':
        product['nome'] = request.form.get('nome', '').strip()
        product['categoria'] = request.form.get('categoria', '').strip()
        product['descricao'] = request.form.get('descricao', '').strip()
        product['preco'] = float(request.form.get('preco', '').strip().replace(',', '.'))
        product['quantidade'] = int(request.form.get('quantidade', '').strip())
        product['pagamento'] = request.form.get('pagamento', '').strip()
        product['local_entrega'] = request.form.get('local_entrega', '').strip()
        product['whatsapp'] = request.form.get('whatsapp', '').strip()
        imagem_file = request.files.get('imagem')

        if imagem_file and imagem_file.filename and allowed_file(imagem_file.filename):
            filename = secure_filename(f'{produto_id}_{imagem_file.filename}')
            imagem_file.save(UPLOAD_FOLDER / filename)
            product['imagem'] = filename

        update_product_status(product)
        save_products(products)
        flash('Produto atualizado com sucesso.', 'success')
        return redirect(url_for('meus_produtos'))

    return render_template('editar_produto.html', product=product, user=user)


@app.route('/excluir/<int:produto_id>', methods=['POST'])
@login_required
def excluir(produto_id):
    user = get_current_user()
    products = get_products()
    product = next((p for p in products if p.get('id') == produto_id), None)
    if not product or product.get('usuario_id') != user['id']:
        flash('Produto não encontrado ou acesso negado.', 'danger')
        return redirect(url_for('meus_produtos'))

    products = [p for p in products if p.get('id') != produto_id]
    save_products(products)
    flash('Produto excluído com sucesso.', 'success')
    return redirect(url_for('meus_produtos'))


@app.route('/meus_produtos')
@login_required
def meus_produtos():
    user = get_current_user()
    products = [p for p in get_products() if p.get('usuario_id') == user['id']]
    return render_template('meus_produtos.html', products=products, user=user)


@app.route('/sobre')
def sobre():
    return render_template('sobre.html')


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.errorhandler(404)
def page_not_found(error):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(debug=True)
