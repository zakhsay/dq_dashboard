-- Schéma généré depuis dq_engine/db.py

CREATE TABLE [DIM_SEGMENT] (
	segment NVARCHAR(30) NOT NULL, 
	type_client NVARCHAR(2) NULL, 
	libelle_type NVARCHAR(30) NULL, 
	ordre SMALLINT NULL, 
	PRIMARY KEY (segment)
);

CREATE TABLE [DIM_SNAPSHOT] (
	snapshot_date DATE NOT NULL, 
	annee SMALLINT NULL, 
	mois SMALLINT NULL, 
	libelle_mois NVARCHAR(20) NULL, 
	ordre INTEGER NULL, 
	est_dernier BIT NULL, 
	PRIMARY KEY (snapshot_date)
);

CREATE TABLE [DQ_ALERT] (
	alert_id BIGINT NOT NULL IDENTITY, 
	run_id NVARCHAR(40) NULL, 
	snapshot_date DATE NULL, 
	type_alerte NVARCHAR(30) NULL, 
	niveau NVARCHAR(10) NULL, 
	rule_id NVARCHAR(30) NULL, 
	agence_code NVARCHAR(10) NULL, 
	indicateur NVARCHAR(60) NULL, 
	valeur FLOAT NULL, 
	seuil FLOAT NULL, 
	valeur_precedente FLOAT NULL, 
	message NVARCHAR(400) NULL, 
	PRIMARY KEY (alert_id)
);

CREATE TABLE [DQ_ANOMALY] (
	anomaly_key NVARCHAR(50) NOT NULL, 
	rule_id NVARCHAR(30) NULL, 
	client_id NVARCHAR(12) NULL, 
	agence_code NVARCHAR(10) NULL, 
	segment NVARCHAR(30) NULL, 
	date_premiere_detection DATE NULL, 
	date_derniere_detection DATE NULL, 
	date_correction DATE NULL, 
	statut NVARCHAR(10) NULL, 
	nb_detections INTEGER NULL, 
	PRIMARY KEY (anomaly_key)
);

CREATE TABLE [DQ_CORRECTION] (
	correction_id BIGINT NOT NULL IDENTITY, 
	run_id NVARCHAR(40) NULL, 
	snapshot_date DATE NULL, 
	client_id NVARCHAR(12) NULL, 
	agence_code NVARCHAR(10) NULL, 
	rule_id NVARCHAR(30) NULL, 
	champ NVARCHAR(40) NULL, 
	valeur_actuelle NVARCHAR(255) NULL, 
	valeur_proposee NVARCHAR(255) NULL, 
	type_correction NVARCHAR(30) NULL, 
	auto_applicable BIT NULL, 
	statut NVARCHAR(12) NULL, 
	PRIMARY KEY (correction_id)
);

CREATE TABLE [DQ_DETAIL] (
	detail_id BIGINT NOT NULL IDENTITY, 
	run_id NVARCHAR(40) NULL, 
	snapshot_date DATE NOT NULL, 
	rule_id NVARCHAR(30) NOT NULL, 
	client_id NVARCHAR(12) NOT NULL, 
	agence_code NVARCHAR(10) NULL, 
	segment NVARCHAR(30) NULL, 
	type_client NVARCHAR(2) NULL, 
	champ NVARCHAR(40) NULL, 
	valeur NVARCHAR(255) NULL, 
	date_premiere_detection DATE NULL, 
	anciennete_jours INTEGER NULL, 
	PRIMARY KEY (detail_id)
);

CREATE INDEX [IX_DQ_DETAIL_client] ON [DQ_DETAIL] (client_id);

CREATE INDEX [IX_DQ_DETAIL_date_rule] ON [DQ_DETAIL] (snapshot_date, rule_id);

CREATE TABLE [DQ_RULE] (
	rule_id NVARCHAR(30) NOT NULL, 
	nom NVARCHAR(120) NULL, 
	description NVARCHAR(400) NULL, 
	dimension NVARCHAR(20) NULL, 
	domaine NVARCHAR(20) NULL, 
	gravite NVARCHAR(10) NULL, 
	gravite_libelle NVARCHAR(10) NULL, 
	gravite_ordre SMALLINT NULL, 
	poids FLOAT NULL, 
	seuil FLOAT NULL, 
	champ NVARCHAR(40) NULL, 
	population NVARCHAR(120) NULL, 
	actif BIT NULL, 
	PRIMARY KEY (rule_id)
);

CREATE TABLE [DQ_RUN_LOG] (
	run_id NVARCHAR(40) NOT NULL, 
	snapshot_date DATE NULL, 
	debut DATETIME NULL, 
	fin DATETIME NULL, 
	duree_s FLOAT NULL, 
	statut NVARCHAR(10) NULL, 
	nb_clients INTEGER NULL, 
	nb_regles INTEGER NULL, 
	nb_anomalies INTEGER NULL, 
	score_dq FLOAT NULL, 
	message NVARCHAR(400) NULL, 
	PRIMARY KEY (run_id)
);

CREATE TABLE [DQ_SNAPSHOT] (
	snapshot_id BIGINT NOT NULL IDENTITY, 
	run_id NVARCHAR(40) NULL, 
	snapshot_date DATE NOT NULL, 
	rule_id NVARCHAR(30) NOT NULL, 
	agence_code NVARCHAR(10) NULL, 
	segment NVARCHAR(30) NULL, 
	type_client NVARCHAR(2) NULL, 
	nb_controles INTEGER NULL, 
	nb_anomalies INTEGER NULL, 
	PRIMARY KEY (snapshot_id)
);

CREATE INDEX [IX_DQ_SNAPSHOT_date_rule] ON [DQ_SNAPSHOT] (snapshot_date, rule_id);

CREATE TABLE [DQ_SNAPSHOT_CLIENT] (
	id BIGINT NOT NULL IDENTITY, 
	run_id NVARCHAR(40) NULL, 
	snapshot_date DATE NOT NULL, 
	agence_code NVARCHAR(10) NULL, 
	segment NVARCHAR(30) NULL, 
	type_client NVARCHAR(2) NULL, 
	nb_clients INTEGER NULL, 
	nb_clients_ko INTEGER NULL, 
	nb_clients_ko_critique INTEGER NULL, 
	nb_anomalies INTEGER NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX [IX_DQ_SNAPSHOT_CLIENT_date] ON [DQ_SNAPSHOT_CLIENT] (snapshot_date);

CREATE TABLE [REF_AGENCE] (
	agence_code NVARCHAR(10) NOT NULL, 
	agence_nom NVARCHAR(80) NULL, 
	ville NVARCHAR(50) NULL, 
	gouvernorat NVARCHAR(50) NULL, 
	region NVARCHAR(30) NULL, 
	latitude FLOAT NULL, 
	longitude FLOAT NULL, 
	PRIMARY KEY (agence_code)
);

CREATE TABLE [REF_CLIENT] (
	client_id NVARCHAR(12) NOT NULL, 
	type_client NVARCHAR(2) NULL, 
	segment NVARCHAR(30) NULL, 
	agence_code NVARCHAR(10) NULL, 
	date_creation DATE NULL, 
	civilite NVARCHAR(5) NULL, 
	nom NVARCHAR(80) NULL, 
	prenom NVARCHAR(80) NULL, 
	sexe NVARCHAR(1) NULL, 
	date_naissance DATE NULL, 
	raison_sociale NVARCHAR(150) NULL, 
	forme_juridique NVARCHAR(10) NULL, 
	nationalite NVARCHAR(2) NULL, 
	pays_residence NVARCHAR(2) NULL, 
	statut_residence NVARCHAR(15) NULL, 
	type_piece NVARCHAR(15) NULL, 
	num_piece NVARCHAR(30) NULL, 
	date_expiration_piece DATE NULL, 
	telephone NVARCHAR(30) NULL, 
	email NVARCHAR(120) NULL, 
	adresse NVARCHAR(150) NULL, 
	ville NVARCHAR(50) NULL, 
	code_postal NVARCHAR(10) NULL, 
	profession NVARCHAR(50) NULL, 
	niveau_risque NVARCHAR(10) NULL, 
	is_pep SMALLINT NULL, 
	fatca_statut NVARCHAR(15) NULL, 
	date_dernier_kyc DATE NULL, 
	PRIMARY KEY (client_id)
);
