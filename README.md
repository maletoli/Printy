# Print Fácil — desenvolvimento em dupla

Primeira etapa: captura manual do monitor principal com salvamento automático
em PNG. Seleção de área fica para uma próxima etapa juntos.

`atalhos.py` contém o suporte a Ctrl + PrintScreen global no Windows, usando
a API do próprio sistema. A conexão com `app.py` é o próximo exercício do
usuário: importar `registrar_ctrl_print` e chamar
`registrar_ctrl_print(janela, ao_capturar)` antes de `janela.mainloop()`.
A função `ao_capturar` deve chamar `capturar_tela`, atualizar o status e tratar
erros. O atalho requer o aplicativo em execução; pode ser usado com sua janela
minimizada e é liberado quando ela fecha. Se outra aplicação já tiver reservado
a combinação, o registro pode falhar com OSError. Ainda falta validar o atalho
no desktop do usuário. O ZIP anterior não inclui este novo módulo.

## Divisão

- **Minha parte (assistente):** `captura.py`, captura e salvamento sem sobrescrita.
- **Sua parte:** `app.py`, interface Tkinter com botão, escolha de pasta e status.
- **Juntos:** integrar, testar no seu PC e acrescentar seleção de área.

`app.py` abre uma janela vazia de propósito. As tarefas estão comentadas no
arquivo para você implementar. Comece pelos Labels e pelo botão de captura.

## Preparar e executar

Abra o terminal nesta pasta, com Python 3.10 ou superior disponível:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe captura.py
.\.venv\Scripts\python.exe app.py
```

`captura.py` já tira uma captura quando executado diretamente. Ela fica na
pasta `capturas`, ao lado do código, e o terminal mostra o caminho completo.

## Conectar sua interface

```python
from captura import capturar_tela

caminho = capturar_tela(pasta_escolhida)
print(caminho.name)  # nome com extensão
print(caminho)       # caminho completo
```

A função salva automaticamente e retorna um `pathlib.Path`. Falhas de captura,
permissão ou disco podem gerar `OSError`; sua interface deve mostrar a mensagem.

O nome inclui data, hora e microssegundos. Se já existir, acrescenta `_001`,
`_002` etc. A proteção real vem do modo `xb`, que impede abrir um arquivo
existente para escrita, inclusive quando capturas acontecem simultaneamente.

## Testes

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Os testes verificam colisão de nomes e gravações simultâneas usando imagens
artificiais. A captura real precisa ser validada no desktop Windows.

Nesta sessão, os atalhos `python` e `py` do Windows não iniciaram. Portanto,
os testes e a captura real ainda não foram executados pelo assistente.

Referência: https://pillow.readthedocs.io/en/stable/reference/ImageGrab.html
