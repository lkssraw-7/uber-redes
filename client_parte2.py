import socket
import threading
import sys
import os

HOST = '127.0.0.1'
PORT = 5000

# Controlador mestre de vida do cliente. Se false, todas as threads devem colapsar elegantemente
conectado = True

def enviar_comandos(client):
    global conectado
    while conectado:
        try:
            # Pede o texto
            comando = input()

            # No exato momento do enter checa se fomos derrubados
            if not conectado:
                break
                
            if not comando:
                continue

            client.send(comando.encode())

            if comando == ":quit":
                conectado = False
                break

        except Exception:
            # Control C no terminal ou quebra de pipe, se afunda quietamente.
            conectado = False
            break

def receber_mensagens(client):
    global conectado
    while conectado:
        try:
            msg = client.recv(1024)
            # Se mensagem for bYtes vazios, a rede central caiu a faca
            if not msg:
                print("\n[ALERTA] Servidor desligado inesperadamente! Pressione ENTER para fechar a tela...")
                conectado = False
                break

            print(msg.decode())

        except Exception:
            # Qualquer trace vindo do .recv como ConnectionResetError (Host Capped) é abafado
            print("\n[ERRO] A comunicação contínua com a base foi partida devido a falhas. O sistema foi finalizado.")
            conectado = False
            break

def iniciar_cliente():
    global conectado

    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    except Exception as e:
        print("[ERRO FATAL] Placa de internet do computador não autoriza redes Python.")
        os._exit(1)
        
    try:
        print(f"Buscando Central em {HOST}:{PORT} ...")
        client.connect((HOST, PORT))
    except Exception as e:
        # Pega a "Connection Refused 10061" sem TraceBack vermelho:
        print(f"[FALHA DE COMUNICAÇÃO] O Servidor Central encontra-se inativo e não pode ser logado.")
        print(f"Por favor ligue ele com o comando 'python server_commit2.py 5' noutro Terminal.")
        os._exit(1)

    try:
        msg = client.recv(1024).decode()
        
        # O Server lotado joga print de Max Conexoes antes mesmo de pedir nome e vai fechar na sua cara la atras
        if "[ERRO]" in msg:
            print(msg)
            try: client.close()
            except Exception: pass
            os._exit(0)

        print(msg, end="")

        nome = input()
        
        # Evitando erro the "Empty Input" para nome fantasma
        if not nome.strip():
            print("[ERRO TENTATIVA] Nome inválido.")
            try: client.close()
            except Exception: pass
            os._exit(1)
            
        client.send(nome.encode())
    except Exception:
        print("[ERRO DE REDE] Interrupção logo na fase de Autenticação inicial do Motorista.")
        try: client.close()
        except Exception: pass
        os._exit(1)

    # Motor principal dividindo o tráfego do App do Cliente!
    thread_envio = threading.Thread(target=enviar_comandos, args=(client,))
    thread_recebimento = threading.Thread(target=receber_mensagens, args=(client,))

    # Torna em Daemons para permitirem que o Sys Exit as mate instantaneamente sem bloquear Memoria
    thread_recebimento.daemon = True
    thread_envio.daemon = True

    thread_recebimento.start()
    thread_envio.start()
    
    # Manter a Câmera Principal (A raiz main.py) Viva enquanto 'conectado' for sim!
    while conectado:
        try:
            # Um .Join Timeout é perfeito para o bloqueio de While, checando o pulso das conexões a cada 1 segundo 
            # Enquanto libera o Kernel de perceber o evento do Operador do usuário para Apertar Control-C
            thread_recebimento.join(1)
            
            if not thread_recebimento.is_alive():
                # A Thread Escutando morreu (Server Caiu). Ele afunda consigo o main script inteiro do client.
                break
        except KeyboardInterrupt:
            # Trata o Teclado!
            print("\n[INFO] Um fechamento externo (CTRL-C) foi engatilhado.")
            conectado = False
            try: 
                client.send(":quit".encode()) 
            except Exception: 
                pass
            break

    # Se saiu do loop, derruba Socket perfeitamente sem Traços
    try:
        client.close()
    except Exception:
        pass
    
    sys.exit(0)

if __name__ == "__main__":
    iniciar_cliente()