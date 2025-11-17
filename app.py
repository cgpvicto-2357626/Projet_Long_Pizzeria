from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from db import get_db_connection
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)

MAX_GARNITURES = 4

# charger ce qu'on a besoin 
def charger_options(conn):
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nom FROM croutes")
    croutes = cursor.fetchall()
    cursor.execute("SELECT id, nom FROM sauces")
    sauces = cursor.fetchall()
    cursor.execute("SELECT id, nom FROM garnitures")
    garnitures = cursor.fetchall()
    cursor.close()
    return croutes, sauces, garnitures

# trouver l'id du statut existant
def obtenir_id_statut(cursor, nom_statut):
# f"" : https://stackoverflow.com/questions/63149090/what-does-f-do-in-python-flask-before-string
    cursor.execute(f"SELECT id FROM status WHERE nom = '{nom_statut}' LIMIT 1") 
    row = cursor.fetchone()
    if row:
        return row[0]
    else:
        return None

# retourne l'id du client existant ou crée un nouveau client.
def trouver_ou_creer_client(cursor, nom, numero_telephone, adresse):
    cursor.execute(f"SELECT id FROM clients WHERE numero_telephone = '{numero_telephone}' LIMIT 1")
    row = cursor.fetchone()
    if row:
        return row[0]
    else: 
        cursor.execute(f"INSERT INTO clients (nom, numero_telephone, adresse_livraison) VALUES ('{nom}', '{numero_telephone}', '{adresse}')")
        return cursor.lastrowid

# créer commande du pizza avec sauce, croute, garnitures, date et l'ajoute à la file livraisons_attente.
def creer_commande(cursor, client_id, croute_id, sauce_id, notes, garnitures_ids):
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


# les routes

# inspiré de: https://tedboy.github.io/flask/generated/flask.send_from_directory.html 
@app.route('/styles/<path:filename>')
def importer_css(filename):
    return send_from_directory(os.path.join(app.root_path, 'templates', 'styles'), filename)
# fin du code inspiré


# route accueil
@app.route('/')
def accueil():
    return render_template('index.html')
# route clients
@app.route('/clients')
def commander():
    conn = get_db_connection()
    croutes, sauces, garnitures = charger_options(conn)
    conn.close()
    return render_template('clients.html', croutes=croutes, sauces=sauces, garnitures=garnitures, MAX_GARNITURES=MAX_GARNITURES)


# route details
@app.route('/details', methods=['POST'])
def details():
    nom = request.form['nom']
    numero_telephone = request.form['numero_telephone']
    adresse = request.form['adresse']
    croute_id = request.form['croute']
    sauce_id = request.form['sauce']
    garnitures_ids = request.form.getlist('garnitures')
    notes = request.form['notes']

    # code inspirée de chat gpt : vérifier le nombre de garnitures
    if len(garnitures_ids) == 0:
        message = "Vous devez choisir au moins une garniture."
        return render_template('message.html', message=message)

    if len(garnitures_ids) > MAX_GARNITURES:
        message = f"Vous ne pouvez pas choisir plus de {MAX_GARNITURES} garnitures."
        return render_template('message.html', message=message)
    # fin du code inspiré

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(f"SELECT id, nom FROM croutes WHERE id = {croute_id}")
    croute = cursor.fetchone()
    cursor.execute(f"SELECT id, nom FROM sauces WHERE id = {sauce_id}")
    sauce = cursor.fetchone()
    
    garnitures = []
    if garnitures_ids:
        ids = ",".join(garnitures_ids) 
        cursor.execute(f"SELECT id, nom FROM garnitures WHERE id IN ({ids})")
        garnitures = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('details.html', nom=nom, numero_telephone=numero_telephone, adresse=adresse, croute=croute, sauce=sauce, garnitures=garnitures, garnitures_ids=garnitures_ids, notes=notes, MAX_GARNITURES=MAX_GARNITURES)


# route confirmer
@app.route('/confirmer', methods=['POST'])
def confirmer():
    nom = request.form['nom']
    numero_telephone = request.form['numero_telephone']
    adresse = request.form['adresse']
    croute_id = request.form['croute']
    sauce_id = request.form['sauce']
    garnitures_ids = request.form.getlist('garnitures_ids')
    notes = request.form['notes']

    conn = get_db_connection()
    cursor = conn.cursor()
    client_id = trouver_ou_creer_client(cursor, nom, numero_telephone, adresse)
    creer_commande(cursor, client_id, croute_id, sauce_id, notes, garnitures_ids)
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('accueil'))


# route commande détail
@app.route('/commande/<int:commande_id>')
def commande_detail(commande_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # récup la commande avec ses infos
    cursor.execute(f"""SELECT c.id AS commande_id, s.nom AS statut, cl.nom AS client, cl.numero_telephone, cl.adresse_livraison, 
                p.id AS pizza_id, p.notes, r.nom AS croute, so.nom AS sauce FROM commandes c
                JOIN clients cl ON cl.id = c.client_id
                JOIN pizzas p ON p.commande_id = c.id
                JOIN croutes r ON r.id = p.croute_id
                JOIN sauces so ON so.id = p.sauce_id    
                JOIN status s ON s.id = c.status_id
                WHERE c.id = ({commande_id}) """)
    commande = cursor.fetchone()
    # réucp garnitures dans la pizza
    garnitures = []
    if commande != None and commande['pizza_id'] != None:
        cursor.execute(f"""SELECT g.nom FROM garnitures g
        JOIN garnitures_pizza gp ON gp.garniture_id = g.id
        WHERE gp.pizza_id = {commande['pizza_id']} """)
        
        rows = cursor.fetchall()
        for row in rows:
            nom = row['nom']
            garnitures = garnitures + [nom]
    cursor.close()
    conn.close()

    return render_template('commande_detail.html', commande=commande, garnitures=garnitures)


# route livraisons: affiche les livraisons en attente
@app.route('/livraisons')
def livraisons():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(""" SELECT la.date_ajout, c.id AS commande_id, cl.nom AS client, cl.numero_telephone, cl.adresse_livraison FROM livraisons_attente la
        JOIN commandes c ON c.id = la.commande_id
        JOIN clients cl ON cl.id = c.client_id
        ORDER BY la.date_ajout DESC """)
    livraisons = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('livraisons.html', livraisons=livraisons)


# route completer : mettre la commande livree
@app.post('/livraisons/<int:commande_id>/completer')
def completer(commande_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    # vérifier si status livree
    cursor.execute("SELECT id FROM status WHERE nom = 'livree'")
    row = cursor.fetchone()
    if row:
        statut_id = row[0]
    cursor.execute(f"UPDATE commandes SET status_id = {statut_id} WHERE id = {commande_id}")
    cursor.execute(f"DELETE FROM livraisons_attente WHERE commande_id = {commande_id}")
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('livraisons'))


if __name__ == '__main__':
    app.run(debug=True)