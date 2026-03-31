import socket
import threading
import random
import time
import json            
import sys             
import os
import signal
from datetime import datetime

#config server
HOST = '127.0.0.1'
PORT = 5000

try:
    if len(sys.argv) > 1:
        MAX_CONEXOES = int(sys.argv[1])
    else:
        MAX_CONEXOES = 5
except Exception:
    MAX_CONEXOES = 5

lock = threading.Lock()

motoristas = {}
fila_motoristas = []

ARQUIVO_DADOS = "motoristas.json"

def carregar_dados():
    global motoristas
    try:
        if os.path.exists(ARQUIVO_DADOS):
            with open(ARQUIVO_DADOS, "r") as f:
                motoristas = json.load(f)
        else:
            motoristas = {}
    except Exception:
        motoristas = {}

def salvar_dados():
    try:
        with open(ARQUIVO_DADOS, "w") as f:
            json.dump(motoristas, f)
        print("[INFO] Dados de motoristas salvos com sucesso na persistência.")
    except Exception as e:
        print(f"[ERRO] Falha ao tentar salvar os dados no disco: {e}")

def desconectar_cliente(nome, conn):
    """Método seguro global para derrubar e limpar motoristas inativos."""
    with lock:
        if nome in motoristas:
            motorista = motoristas[nome]
            motorista['ativo'] = False
            
            # Se estava em corrida, cancela para liberar estado
            if motorista.get("em_corrida"):
                motorista["em_corrida"] = False
            motorista["ultima_chamada"] = None
            
        if nome in fila_motoristas:
            fila_motoristas.remove(nome)
            
    try:
        conn.close()
    except Exception:
        pass
        
    print(f"[INFO] Cliente '{nome}' foi completamente removido e desconectado.")

def receber_comandos(conn, nome):
    while True:
        try:
            dados = conn.recv(1024)
            # Se vier vazio, o socket do lado de la caiu / encerrou sem avisar
            if not dados:
                break
                
            comando = dados.decode().strip()
            if not comando:
                continue

            with lock:
                motorista = motoristas[nome]

                if comando == ":accept":
                    if motorista["ultima_chamada"]:
                        motorista["em_corrida"] = True
                        valor = motorista["ultima_chamada"]["valor"]
                        motorista["saldo"] += valor
                        motorista["ultima_chamada"] = None
                        
                        # Salva dado persistente após ganho!
                        salvar_dados()
                        try:
                            conn.send(f"[OK] Corrida aceita! +R${valor}\n".encode())
                        except Exception: pass
                    else:
                        try:
                            conn.send("[INFO] Nenhuma corrida disponível\n".encode())
                        except Exception: pass

                elif comando == ":cancel":
                    if motorista["em_corrida"]:
                        motorista["em_corrida"] = False
                        motorista["ultima_chamada"] = None
                        try:
                            conn.send("[INFO] Corrida cancelada\n".encode())
                        except Exception: pass
                    else:
                        try:
                            conn.send("[INFO] Você não está em uma corrida\n".encode())
                        except Exception: pass
                
                elif comando == ":status":
                    status = "EM CORRIDA" if motorista["em_corrida"] else "LIVRE"
                    posicao = fila_motoristas.index(nome) + 1 if nome in fila_motoristas else -1
                    msg = (
                        f"[STATUS]\n"
                        f"Posição na fila: {posicao}\n"
                        f"Saldo total: R${motorista['saldo']}\n"
                        f"Estado: {status}\n"
                    )
                    try:
                        conn.send(msg.encode())
                    except Exception: pass
                    
                elif comando == ":quit":
                    try:
                        conn.send("[INFO] Desconectando...\n".encode())
                    except Exception: pass
                    break
                else:
                    try:
                        conn.send('[ERRO] Comando inválido\n'.encode())
                    except Exception: pass

                try:
                    conn.send(f"Você executou: {comando}\n".encode())    
                except Exception: pass

        except Exception:
            # Captura ConnectionResetError e genéricos sem Printar o Traceback avermelhado!
            break

    # Independente do que causou o break (erro de conexão ou quit intencional)
    # Limpamos os resquícios dele na base:
    desconectar_cliente(nome, conn)


def gerar_chamadas(conn, nome):
    while True:
        try:
            # Pausa para sortear e checar
            time.sleep(random.randint(5, 10))
        except Exception:
            break

        with lock:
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

            try:
                conn.send(alerta.encode())
            except Exception:
                # Se não conseguir enviar, desiste silenciosamente pro receber_comandos cuidar da limpeza
                pass

        try:
            time.sleep(8)
        except Exception:
            break

        with lock:
            if nome not in motoristas or not motoristas[nome].get('ativo', False):
                break

            motorista = motoristas[nome]
            if motorista.get("ultima_chamada"):
                aumentar = random.choice([True, False])
                if aumentar:
                    motorista["ultima_chamada"]["valor"] += 10
                    try:
                        conn.send("[INFO] Passageiro aumentou o valor em R$10!\n".encode())
                    except Exception: pass
                else:
                    motorista["ultima_chamada"] = None
                    try:
                        conn.send("[INFO] Passageiro cancelou a corrida.\n".encode())
                    except Exception: pass

def handle_cliente(conn, addr):
    try:
        conn.send("Digite seu nome: ".encode())
        dados = conn.recv(1024)
        if not dados:
            try: conn.close()
            except Exception: pass
            return
            
        nome = dados.decode().strip()
        if not nome:
            try: conn.close()
            except Exception: pass
            return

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

            if nome not in fila_motoristas:
                fila_motoristas.append(nome)

            saldo = motoristas[nome]["saldo"]

        horario = datetime.now().strftime("%H:%M:%S")

        try:
            conn.send(f'{horario}: CONECTADO!\n'.encode())
            conn.send(f"[INFO] Bem vindo {nome}!\n\n Saldo atual: R${saldo}\n".encode())
        except Exception:
            # Se explodir no envio de boas vindas derruba silenciosamente
            desconectar_cliente(nome, conn)
            return

        print(f"{horario} - Cliente logado: {nome} (Endereço: {addr})")

        thread1 = threading.Thread(target=receber_comandos, args=(conn, nome))
        thread2 = threading.Thread(target=gerar_chamadas, args=(conn, nome))

        # Configurações de Threads Daemon farão elas morrerem se o Servidor Main capotar.
        thread1.daemon = True
        thread2.daemon = True
        
        thread1.start()
        thread2.start()

    except Exception:
        try: conn.close()
        except Exception: pass

def signal_handler(sig, frame):
    print(f"\n\n[INFO] SINAL de biblioteca externa ({sig}) interceptado. O módulo 'signal' entrou em ação...")
    print("[INFO] Iniciando rotina de Salvamento Mestre dos Dados (JSON) pelo Handler...")
    salvar_dados()
    print("[INFO] Fechamento Seguro concluído livre de vazamentos de Kernel. Saindo...")
    os._exit(0)

def iniciar_servidor():
    # Inscreve os interceptadores logo ao ligar!
    signal.signal(signal.SIGINT, signal_handler)
    try: signal.signal(signal.SIGTERM, signal_handler)
    except Exception: pass # Segurança anti-crashes nativos para Windows

    carregar_dados()

    try:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Permite reutilizar a porta para não dar WinError 10048 no rebute do script
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(MAX_CONEXOES)
    except Exception as e:
        print(f"[ERRO CRÍTICO] Impossível subir servidor em {HOST}:{PORT}.")
        os._exit(1)

    print(f"===========================================================")
    print(f"Servidor Iniciado com Sucesso. Limite de Conexões: {MAX_CONEXOES}")
    print(f"Aguardando chamadas em {HOST}:{PORT}")
    print(f"[INFO] Para desligar com Segurança e salvar os dados, pressione: CTRL+C")
    print(f"===========================================================")

    # Define um tempo limite de 1 segundo para a função accept().
    # Isso é OBRIGATÓRIO no Windows, senão o accept() trava a aba no nível do Kernel 
    # e impede que o Python tenha tempo de escutar o sinal do teclado (CTRL-C)!
    server.settimeout(1.0)

    try:
        # Loop Mestre Infinito
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                # O Socket acorda de 1 em 1 segundo. Se não tiver cliente ligando, ele simplesmente
                # checa a fila de CTRL-C e volta para o accept() transparentemente!
                continue
            except Exception:
                continue

            with lock:
                if len(fila_motoristas) >= MAX_CONEXOES:
                    try:
                        conn.send(f"\n[ERRO] A Base de Motoristas está lotada e operando no Máximo ({MAX_CONEXOES}).\nTente desconectar e entrar mais tarde...\n".encode())
                        conn.close()
                    except Exception: pass
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] - Uma conexão intrusa de {addr} foi barrada (Limite de Capacidade).")
                    continue

            # Inicia para quem passou na validação de capacidade!
            thread = threading.Thread(target=handle_cliente, args=(conn, addr))
            thread.daemon = True
            thread.start()

    except KeyboardInterrupt:
        # Pega a Interrupção manual do ser humano (CTRL-C) para que não cospe rastros no terminal.
        print("\n\n[INFO] COMANDO DE DESLIGAMENTO DETECTADO (CTRL-C). O Processo de finalização foi ativado...")
    
    except Exception:
        # Para que qualquer outro Traceback imprevisível suma no éter.
        print("\n[FALHA] Uma quebra de estrutura não identificável derrubou o servidor central.")
        
    finally:
        # Esteja dando CTRL-C ou Erro Fatal, vai tentar blindar por fim garantindo que o dinheiro e contas se mantenham seguros no JSON:
        print("[INFO] Gerando rotina de Salvamento de Emergência dos Motoristas...")
        salvar_dados()
        
        # Desliga Socket Primordial por desencargo
        try:
            server.close()
        except Exception: pass
        
        print("[INFO] Fechamento Seguro concluído.")
        sys.exit(0)

if __name__ == "__main__":
    iniciar_servidor()