import socket
import threading
import random
import time
import json            
import sys             
from datetime import datetime

#config server
HOST = '127.0.0.1'
PORT = 5000

MAX_CONEXOES = int(sys.argv[1])

lock = threading.Lock()

motoristas = {}

fila_motoristas = []


ARQUIVO_DADOS = "motoristas.json"


def carregar_dados():
    global motoristas
    try:
        with open(ARQUIVO_DADOS, "r") as f:
            motoristas = json.load(f)
    except:
        motoristas = {}


def salvar_dados():
    with open(ARQUIVO_DADOS, "w") as f:
        json.dump(motoristas, f)


def receber_comandos(conn, nome):
    while True:
        try:
            comando = conn.recv(1024).decode()

            if not comando:
                break

            with lock:

                motorista = motoristas[nome]

                if comando == ":accept":

                    if motorista["ultima_chamada"]:
                        motorista["em_corrida"] = True
                        valor = motorista["ultima_chamada"]["valor"]

                        # soma valor da corrida ao saldo
                        motorista["saldo"] += valor
                        motorista["ultima_chamada"] = None

                        salvar_dados()

                        conn.send(f"[OK] Corrida aceita! +R${valor}\n".encode())

                    else:
                        conn.send(
                            "[INFO] Nenhuma corrida disponível\n".encode()
                        )

                elif comando == ":cancel":
                    if motorista["em_corrida"]:
                        motorista["em_corrida"] = False
                        motorista["ultima_chamada"] = None
                        conn.send("[INFO] Corrida cancelada\n".encode())
                    else:
                        conn.send("[INFO] Você não está em uma corrida\n".encode())
                
                elif comando == ":status":

                    status = "EM CORRIDA" if motorista["em_corrida"] else "LIVRE"
                    posicao = fila_motoristas.index(nome) + 1 if nome in fila_motoristas else -1

                    msg = (
                        f"[STATUS]\n"
                        f"Posição na fila: {posicao}\n"
                        f"Saldo total: R${motorista['saldo']}\n"
                        f"Estado: {status}\n"
                    )

                    conn.send(msg.encode())
                    

                elif comando == ":quit":

                    conn.send("[INFO] Desconectando...\n".encode())
                    motorista['ativo'] = False

                    if nome in fila_motoristas:    
                        fila_motoristas.remove(nome)
                        conn.send("[INFO] Desconectado\n".encode())

                    break
                else:
                    conn.send('[ERRO] Comando inválido\n'.encode())

                conn.send(f"Você executou: {comando}\n".encode())    


        except:
            break

    conn.close()


def gerar_chamadas(conn, nome):

    while True:

        time.sleep(random.randint(5, 10))

        with lock:
            
            # apenas o primeiro da fila recebe corrida
            if nome not in motoristas or not motoristas[nome].get('ativo', False):
                break

            if not fila_motoristas or fila_motoristas[0] != nome:
                continue

            motorista = motoristas[nome]

            if motorista["em_corrida"]:
                continue

            distancia_inicio = random.randint(1, 10)
            distancia_corrida = random.randint(5, 30)
            valor = random.randint(20, 100)

            motorista["ultima_chamada"] = {
                "dist_inicio": distancia_inicio,
                "dist_corrida": distancia_corrida,
                "valor": valor
            }

            alerta = (
                f"\n[ALERTA] NOVA CORRIDA!\n"
                f"Distância até passageiro: {distancia_inicio} km\n"
                f"Distância da corrida: {distancia_corrida} km\n"
                f"Valor: R$ {valor}\n"
                f"Digite :accept para aceitar.\n"
            )

            conn.send(alerta.encode())

        time.sleep(8)

        with lock:

            if nome not in motoristas or not motoristas[nome].get('ativo', False):
                break

            motorista = motoristas[nome]

            if motorista["ultima_chamada"]:

                aumentar = random.choice([True, False])

                if aumentar:

                    motorista["ultima_chamada"]["valor"] += 10

                    conn.send("[INFO] Passageiro aumentou o valor em R$10!\n".encode())

                else:

                    motorista["ultima_chamada"] = None

                    conn.send("[INFO] Passageiro cancelou a corrida.\n".encode())



def handle_cliente(conn):

    try:

        conn.send("Digite seu nome: ".encode())
        nome = conn.recv(1024).decode().strip()

        with lock:

            if nome not in motoristas:

                motoristas[nome] = {
                    "saldo": 0,
                    "em_corrida": False,
                    "ultima_chamada": None,
                    "ativo": True
                }
            else:
                motoristas[nome]["ativo"] = True

            # motorista entra na fila
            fila_motoristas.append(nome)

            saldo = motoristas[nome]["saldo"]

        horario = datetime.now().strftime("%H:%M:%S")

        conn.send(f'{horario}: CONECTADO!\n'.encode())
        conn.send(f"[INFO] Bem vindo {nome}!\n\n Saldo atual: R${saldo}\n".encode())

        thread1 = threading.Thread(target=receber_comandos,args=(conn, nome))
        thread2 = threading.Thread( target=gerar_chamadas,args=(conn, nome))

        thread1.start()
        thread2.start()

    except:
        conn.close()


def iniciar_servidor():

    carregar_dados()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(MAX_CONEXOES)

    print(f"Servidor iniciado. Limite de conexões: {MAX_CONEXOES}")

    conexoes_ativas = 0

    while True:

        conn, addr = server.accept()

        with lock:
            if len(fila_motoristas) >= MAX_CONEXOES:
                conn.send("[ERRO] Servidor lotado\n".encode())
                conn.close()
                continue

        horario = datetime.now().strftime("%H:%M:%S")
        print(f"{horario} - Conexão de {addr}")

        thread = threading.Thread(target=handle_cliente, args=(conn,))
        thread.start()

iniciar_servidor()