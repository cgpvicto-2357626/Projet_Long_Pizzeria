from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from db import get_db_connection
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

MAX_GARNITURES = 4



def erreur(message):
    """
    affiche un message d'erreur
    paramètres:
        message (str): le message d'erreur à afficher
    retourne:
        une vue HTML contenant le message d'erreur
    """
    return render_template("message.html", message=message)


def charger_options(conn):
    """
    charge les options qu'on a besoin 
    paramètres:
        conn (mySQLConnection): connexion à la base de donnees
    retourne:
        trois listes contenant les croûtes, sauces et garnitures disponibles
    exceptions:
        erreur si la base de donnees ne répond pas
    """
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nom FROM croutes")
    croutes = cursor.fetchall()
    cursor.execute("SELECT id, nom FROM sauces")
    sauces = cursor.fetchall()
    cursor.execute("SELECT id, nom FROM garnitures")
    garnitures = cursor.fetchall()
    cursor.close()
    return croutes, sauces, garnitures


def obtenir_id_statut(cursor, nom_statut):
    """
    récupère l'id d'un statut existant selon son nom
    paramètres:
        cursor (MySQLCursor): curseur de base de donnees
        nom_statut (str): nom du statut recherché
    retourne:
        int | None: l'id du statut s'il existe, sinon None
    exceptions:
        erreur si la requête SQL echoue
    """
    # f"" : https://stackoverflow.com/questions/63149090/what-does-f-do-in-python-flask-before-string
    cursor.execute(f"SELECT id FROM status WHERE nom = '{nom_statut}' LIMIT 1") 
    row = cursor.fetchone()
    if row:
        return row[0]
    else:
        return None

def trouver_ou_creer_client(cursor, nom, numero_telephone, adresse):
    """
    trouve un client existant selon son numéro de téléphone, ou crée s'il n'existe pas
    paramètres:
        cursor (MySQLCursor): curseur de base de donnees
        nom (str): nom du client
        numero_telephone (str): numéro de téléphone du client
        adresse (str): adresse de livraison
    retourne:
        int: l'id du client existant ou le créer
    exceptions:
        erreur si l'insertion ou la recherche SQL echoue
    """
    cursor.execute(f"SELECT id FROM clients WHERE numero_telephone = '{numero_telephone}' LIMIT 1")
    row = cursor.fetchone()
    if row:
        return row[0]
    else: 
        cursor.execute(f"INSERT INTO clients (nom, numero_telephone, adresse_livraison) VALUES ('{nom}', '{numero_telephone}', '{adresse}')")
        return cursor.lastrowid


def creer_commande(cursor, client_id, croute_id, sauce_id, notes, garnitures_ids):
    """
    crée une commande complète avec pizza et garnitures
    paramètres:
        cursor (MySQLCursor): curseur de base de donnees
        client_id (int): id du client 
        croute_id (int): id de la croûte choisi
        sauce_id (int): id de la sauce choisi
        notes (str): notes du client
        garnitures_ids (list[int]): liste des ids de garnitures choisis
    retourne:
        int: l'id de la commande créée
    exceptions:
        erreur si une insertion SQL echoue
    """
    cursor.execute("SELECT id FROM status WHERE nom = 'en_livraison'")
    row = cursor.fetchone()
    if row:
        statut_id = row[0]
    else:
        cursor.execute("INSERT INTO status (nom) VALUES ('en_livraison')")
        statut_id = cursor.lastrowid

    date_commande = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # https://www.programiz.com/python-programming/datetime/strftime

    cursor.execute(f"INSERT INTO commandes (client_id, status_id, date_commande) VALUES ({client_id}, {statut_id}, '{date_commande}')")
    commande_id = cursor.lastrowid

    cursor.execute(f"INSERT INTO pizzas (commande_id, croute_id, sauce_id, notes) VALUES ({commande_id}, {croute_id}, {sauce_id}, '{notes}')")
    pizza_id = cursor.lastrowid

    for garniture_id  in garnitures_ids:
        cursor.execute(f"INSERT INTO garnitures_pizza (pizza_id, garniture_id) VALUES ({pizza_id}, {garniture_id })")
        
    return commande_id

# ------------ routes ------------#

# inspiré de: https://tedboy.github.io/flask/generated/flask.send_from_directory.html 
@app.route('/styles/<path:filename>')
def importer_css(filename):
    """
    importer les fichiers css pour les utiliser dans les pages html du dossier template
    """
    return send_from_directory(os.path.join(app.root_path, 'templates', 'styles'), filename)
# fin du code inspiré


@app.route('/')
def accueil():
    """
    affiche la page d'accueil principale du site: index.html
    retourne:
        HTML: contenu html de la page d'accueil
    """
    return render_template('index.html')


@app.route('/clients')
def commander():
    """
    affiche la page de commande client avec les options : croûte, sauce et garnitures
    retourne:
        HTML: contenu html du formulaire de commande
    exceptions:
        erreur si la connexion echoue
    """
    try:
        conn = get_db_connection()
        croutes, sauces, garnitures = charger_options(conn)
        conn.close()
    except Exception:
        return erreur("Erreur de connexion à la base de donnees.")
    return render_template('clients.html', croutes=croutes, sauces=sauces, garnitures=garnitures, MAX_GARNITURES=MAX_GARNITURES)


@app.route('/details', methods=['POST'])
def details():
    """
    affiche les détails de la commande avant la confirmation finale
    retourne:
        HTML: page html affichant le résumé de la commande
    exceptions:
        erreur si la récupération des donnees SQL echoue
    """
    nom = request.form['nom']
    numero_telephone = request.form['numero_telephone']
    adresse = request.form['adresse']
    croute_id = request.form['croute']
    sauce_id = request.form['sauce']
    garnitures_ids = request.form.getlist('garnitures')
    notes = request.form['notes']

    # code inspirée de chat gpt : vérifier le nombre de garnitures
    if len(garnitures_ids) == 0:
        return erreur("Vous devez choisir au moins une garniture.")
    if len(garnitures_ids) > MAX_GARNITURES:
        return erreur(f"Vous ne pouvez pas choisir plus de {MAX_GARNITURES} garnitures.")
    # fin du code inspiré

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"SELECT id, nom FROM croutes WHERE id = {croute_id}")
        croute = cursor.fetchone()
        cursor.execute(f"SELECT id, nom FROM sauces WHERE id = {sauce_id}")
        sauce = cursor.fetchone()
        ids = ",".join(garnitures_ids)
        cursor.execute(f"SELECT id, nom FROM garnitures WHERE id IN ({ids})")
        garnitures = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception:
        return erreur("Erreur lors de la récupération des donnees.")


    return render_template('details.html', nom=nom, numero_telephone=numero_telephone, adresse=adresse, croute=croute, sauce=sauce, garnitures=garnitures, garnitures_ids=garnitures_ids, notes=notes, MAX_GARNITURES=MAX_GARNITURES)


@app.route('/confirmer', methods=['POST'])
def confirmer():
    """
    confirme la commande du client et l’enregistre dans la base de donnees
    retourne:
        redirect: redirige vers la page d'accueil après enregistrement
    exceptions:
        erreur si l'insertion SQL echoue    
    """
    nom = request.form['nom']
    numero_telephone = request.form['numero_telephone']
    adresse = request.form['adresse']
    croute_id = request.form['croute']
    sauce_id = request.form['sauce']
    garnitures_ids = request.form.getlist('garnitures_ids')
    notes = request.form['notes']

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        client_id = trouver_ou_creer_client(cursor, nom, numero_telephone, adresse)
        creer_commande(cursor, client_id, croute_id, sauce_id, notes, garnitures_ids)
        conn.commit()
        cursor.close()
        conn.close()
    except Exception:
        return erreur("Une erreur est survenue lors de l'enregistrement.")

    return redirect(url_for('accueil'))



@app.route('/commande/<int:commande_id>')
def commande_detail(commande_id):
    """
    affiche les détails complets d'une commande spécifique: client, pizza: garnitures, croute, sauce 
    paramètres:
        commande_id (int): id de la commande à afficher
    retourne:
        HTML: page  affichant les informations détaillées de la commande spécifique
    exceptions:
        erreur si la récupération SQL echoue
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"""SELECT c.id AS commande_id, s.nom AS statut, cl.nom AS client, cl.numero_telephone, cl.adresse_livraison, p.id AS pizza_id, p.notes, r.nom AS croute, so.nom AS sauce FROM commandes c
                JOIN clients cl ON cl.id = c.client_id
                JOIN pizzas p ON p.commande_id = c.id
                JOIN croutes r ON r.id = p.croute_id
                JOIN sauces so ON so.id = p.sauce_id    
                JOIN status s ON s.id = c.status_id
                WHERE c.id = ({commande_id}) """)
        commande = cursor.fetchone()

        garnitures = []
        if commande and commande['pizza_id']:
            cursor.execute(f"""
                SELECT g.nom FROM garnitures g
                JOIN garnitures_pizza gp ON gp.garniture_id = g.id
                WHERE gp.pizza_id = {commande['pizza_id']}""")
            rows = cursor.fetchall()
            garnitures = [row['nom'] for row in rows]
            
        cursor.close()
        conn.close()
    except Exception:
        return erreur("Impossible de charger la commande.")

    return render_template('commande_detail.html', commande=commande, garnitures=garnitures)



@app.route('/livraisons')
def livraisons():
    """
    affiche la liste des commandes en attente de livraison
    retourne:
        HTML: page html contenant la table des livraisons
    exceptions:
        erreur si la lecture SQL echoue
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(""" SELECT la.date_ajout, c.id AS commande_id, cl.nom AS client, cl.numero_telephone, cl.adresse_livraison FROM livraisons_attente la
            JOIN commandes c ON c.id = la.commande_id
            JOIN clients cl ON cl.id = c.client_id
            ORDER BY la.date_ajout DESC """)
        livraisons = cursor.fetchall()
        cursor.close()
        conn.close()
    except Exception:
        return erreur("Impossible de charger la liste des livraisons.")
    
    return render_template('livraisons.html', livraisons=livraisons)



@app.post('/livraisons/<int:commande_id>/completer')
def completer(commande_id):
    """
    marque une commande comme livrée et la retire de la file d’attente
    paramètres:
        commande_id (int): id de la commande à compléter
    retourne:
        redirect: redirige vers la page des livraisons après la mise à jour
    exceptions:
        error si la mise à jour du statut echoue
    """
    try: 
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM status WHERE nom = 'livree'")
        row = cursor.fetchone()
        if row:
            statut_id = row[0]
        cursor.execute(f"UPDATE commandes SET status_id = {statut_id} WHERE id = {commande_id}")
        cursor.execute(f"DELETE FROM livraisons_attente WHERE commande_id = {commande_id}")
        conn.commit()
        cursor.close()
        conn.close()
    except Exception:
        return erreur("Une erreur est survenue lors de la mise à jour du statut.")

    return redirect(url_for('livraisons'))


if __name__ == '__main__':
    app.run(debug=True)