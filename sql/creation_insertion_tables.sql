-- Création la base de données
CREATE DATABASE IF NOT EXISTS pizzeria;
USE pizzeria;

-- création des tables
CREATE TABLE IF NOT EXISTS status (
  id  INT PRIMARY KEY AUTO_INCREMENT,
  nom VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS croutes (
  id  INT PRIMARY KEY AUTO_INCREMENT,
  nom VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS sauces (
  id  INT PRIMARY KEY AUTO_INCREMENT,
  nom VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS garnitures (
  id  INT PRIMARY KEY AUTO_INCREMENT,
  nom VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS clients (
  id                INT PRIMARY KEY AUTO_INCREMENT,
  nom               VARCHAR(50) NOT NULL,
  numero_telephone  VARCHAR(50) NOT NULL,
  adresse_livraison VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS commandes (
  id             INT PRIMARY KEY AUTO_INCREMENT,
  client_id      INT NOT NULL,
  date_commande  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  status_id      INT NOT NULL,
  CONSTRAINT fk_commandes_client FOREIGN KEY (client_id) REFERENCES clients(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_commandes_status FOREIGN KEY (status_id) REFERENCES status(id)
    ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pizzas (
  id          INT PRIMARY KEY AUTO_INCREMENT,
  commande_id INT NOT NULL,
  croute_id   INT NOT NULL,
  sauce_id    INT NOT NULL,
  notes       VARCHAR(200) NULL,
  CONSTRAINT fk_pizzas_commandes FOREIGN KEY (commande_id) REFERENCES commandes(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_pizzas_croutes FOREIGN KEY (croute_id) REFERENCES croutes(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_pizzas_sauces FOREIGN KEY (sauce_id)  REFERENCES sauces(id)
    ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS garnitures_pizza (
  pizza_id     INT NOT NULL,
  garniture_id INT NOT NULL,
  PRIMARY KEY (pizza_id, garniture_id),
  CONSTRAINT fk_gp_pizza FOREIGN KEY (pizza_id) REFERENCES pizzas(id)
    ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_gp_garniture FOREIGN KEY (garniture_id) REFERENCES garnitures(id)
    ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS livraisons_attente (
  id INT PRIMARY KEY AUTO_INCREMENT,
  commande_id INT NOT NULL UNIQUE,
  date_ajout  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_livraison_commande FOREIGN KEY (commande_id) REFERENCES commandes(id)
    ON UPDATE CASCADE ON DELETE CASCADE
);

-- un déclencheur qui après chaque nouvelle commande, l’ajouter à la file

DELIMITER $$

CREATE TRIGGER ajout_commande_livraison AFTER INSERT ON commandes FOR EACH ROW
BEGIN
  IF (SELECT COUNT(*) FROM livraisons_attente WHERE commande_id = NEW.id) > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'cette commande est deja dans la liste des livraisons en attente.';
  ELSE
    INSERT INTO livraisons_attente (commande_id)
    VALUES (NEW.id);
  END IF;
END$$

DELIMITER ;

-- insertion
INSERT INTO status (id, nom) VALUES (1, 'en_livraison'), (2, 'livree');
INSERT INTO croutes (id, nom) VALUES (1, 'classique'), (2, 'mince'), (3, 'epaisse');
INSERT INTO sauces (id, nom) VALUES (1, 'tomate'), (2, 'spaghetti'), (3, 'alfredo');
INSERT INTO garnitures (id, nom) VALUES (1, 'pepperoni'), (2, 'champignons'), (3, 'oignons'), (4, 'poivrons'), (5, 'olives'), (6, 'anchois'), (7, 'bacon'), (8, 'poulet'), (9, 'mais'), (10, 'fromage'), (11, 'piments_forts');	