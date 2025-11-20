import os
import mysql.connector
from dotenv import load_dotenv

# Charger .env
load_dotenv()

# recupere les variables d'environnement
db_host = os.getenv('DB_HOST')
db_user = os.getenv('DB_USER')
db_password = os.getenv('DB_PASSWORD')
db_name = os.getenv('DB_NAME')
db_port = os.getenv('DB_PORT')


def get_db_connection(): 
    """
    crée et retourne une connexion MySQL
    exceptions:
        erreur si la connexion échoue
    """
    try:
        conn = mysql.connector.connect(host=db_host, user=db_user, password=db_password, database=db_name, port=db_port)
        return conn

    except Exception:
        print("Erreur: impossible de se connecter à la base de donnees.")
        return None
    
# tester la connexion
connexion = get_db_connection()
if connexion.is_connected():
    print("Connexion à la base de données good")
else:
    print("Connexion à la base de données bad")