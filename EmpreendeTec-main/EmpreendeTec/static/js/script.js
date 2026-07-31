function confirmarExclusao() {
    return confirm('Tem certeza que deseja excluir este produto?');
}

let tamanhoAtual = 100;
function aumentarFonte() {
    tamanhoAtual += 10;
    document.body.style.fontSize = tamanhoAtual + '%';
}

function diminuirFonte() {
    tamanhoAtual -= 10;
    if (tamanhoAtual < 80) {
        tamanhoAtual = 80;
    }
    document.body.style.fontSize = tamanhoAtual + '%';
}

function modoEscuro() {
    document.body.classList.toggle('dark-mode');
}

window.addEventListener('load', function() {
    document.body.style.opacity = '1';
});
