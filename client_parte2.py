import socket
import threading

HOST = '127.0.0.1'
PORT = 5000


def enviar_comandos(client):
    while True:
        try:
            comando = input()

            if not comando:
                continue

            client.send(comando.encode())

            if comando == ":quit":
                break

        except:
            break


def receber_mensagens(client):
    while True:
        try:
            msg = client.recv(1024).decode()

            if not msg:
                break

            print(msg)

        except:
            break


def iniciar_cliente():

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))

    # recebe prompt do servidor (Digite seu nome)
    msg = client.recv(1024).decode()
    print(msg, end="")

    nome = input()
    client.send(nome.encode())

    thread_envio = threading.Thread(target=enviar_comandos,args=(client,))

    thread_recebimento = threading.Thread(target=receber_mensagens,args=(client,))

    thread_recebimento.start()
    thread_envio.start()
    thread_envio.join()

    # quando usuário sair, fecha conexão
    client.close()


iniciar_cliente()