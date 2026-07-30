/* =================================
   EMPREENDETEC - JAVASCRIPT
================================= */



// ================================
// CONFIRMAÇÃO ANTES DE EXCLUIR
// ================================


function confirmarExclusao(){


    return confirm(
        "Tem certeza que deseja excluir este produto?"
    );


}




// ================================
// MÁSCARA DE TELEFONE
// ================================


const telefone = document.querySelector(
    'input[name="telefone"]'
);



if(telefone){


    telefone.addEventListener(
        "input",
        function(){


            let valor = this.value
            .replace(/\D/g,'');



            if(valor.length > 11){

                valor = valor.substring(0,11);

            }



            if(valor.length <= 10){


                valor = valor.replace(
                    /^(\d{2})(\d)/,
                    "($1) $2"
                );


                valor = valor.replace(
                    /(\d{4})(\d)/,
                    "$1-$2"
                );


            }else{


                valor = valor.replace(
                    /^(\d{2})(\d)/,
                    "($1) $2"
                );


                valor = valor.replace(
                    /(\d{5})(\d)/,
                    "$1-$2"
                );


            }



            this.value = valor;


        }
    );


}







// ================================
// AUMENTAR TAMANHO DA FONTE
// ACESSIBILIDADE
// ================================



let tamanhoAtual = 100;



function aumentarFonte(){


    tamanhoAtual += 10;


    document.body.style.fontSize =
    tamanhoAtual + "%";


}





function diminuirFonte(){


    tamanhoAtual -= 10;


    if(tamanhoAtual < 80){

        tamanhoAtual = 80;

    }


    document.body.style.fontSize =
    tamanhoAtual + "%";


}







// ================================
// MODO ESCURO
// ================================



function modoEscuro(){


    document.body.classList.toggle(
        "dark-mode"
    );


}





// ================================
// ANIMAÇÃO DE CARREGAMENTO
// ================================


window.addEventListener(
"load",
function(){


    document.body.style.opacity = "1";


});
