"""Données de référence pour la génération d'un référentiel client fictif (contexte bancaire tunisien)."""

# code, nom, ville, gouvernorat, région, lat, lon, code postal, poids (volume clients), facteur qualité (1 = moyen)
AGENCES = [
    ("AG001", "Tunis Centre", "Tunis", "Tunis", "Grand Tunis", 36.8065, 10.1815, "1000", 12, 0.7),
    ("AG002", "Les Berges du Lac", "Tunis", "Tunis", "Grand Tunis", 36.8380, 10.2400, "1053", 9, 0.6),
    ("AG003", "Ariana Ville", "Ariana", "Ariana", "Grand Tunis", 36.8625, 10.1956, "2080", 8, 0.9),
    ("AG004", "Ben Arous", "Ben Arous", "Ben Arous", "Grand Tunis", 36.7531, 10.2189, "2013", 7, 1.1),
    ("AG005", "La Marsa", "La Marsa", "Tunis", "Grand Tunis", 36.8782, 10.3247, "2070", 6, 0.8),
    ("AG006", "Sousse Centre", "Sousse", "Sousse", "Sahel", 35.8256, 10.6084, "4000", 8, 1.0),
    ("AG007", "Monastir", "Monastir", "Monastir", "Sahel", 35.7643, 10.8113, "5000", 5, 0.9),
    ("AG008", "Sfax Centre", "Sfax", "Sfax", "Centre-Est", 34.7406, 10.7603, "3000", 9, 1.2),
    ("AG009", "Sakiet Ezzit", "Sakiet Ezzit", "Sfax", "Centre-Est", 34.8000, 10.7600, "3021", 4, 1.5),
    ("AG010", "Nabeul", "Nabeul", "Nabeul", "Nord-Est", 36.4561, 10.7376, "8000", 6, 1.1),
    ("AG011", "Bizerte", "Bizerte", "Bizerte", "Nord-Est", 37.2744, 9.8739, "7000", 5, 1.3),
    ("AG012", "Kairouan", "Kairouan", "Kairouan", "Centre-Ouest", 35.6781, 10.0963, "3100", 4, 1.8),
    ("AG013", "Gabès", "Gabès", "Gabès", "Sud-Est", 33.8815, 10.0982, "6000", 4, 1.6),
    ("AG014", "Gafsa", "Gafsa", "Gafsa", "Sud-Ouest", 34.4250, 8.7842, "2100", 3, 2.0),
    ("AG015", "Djerba Houmt Souk", "Djerba", "Médenine", "Sud-Est", 33.8076, 10.8451, "4180", 4, 1.4),
]

PRENOMS_M = ["Mohamed", "Ahmed", "Ali", "Youssef", "Amine", "Mehdi", "Karim", "Sami", "Walid", "Hichem", "Nabil",
             "Anis", "Bilel", "Skander", "Aymen", "Oussama", "Hamza", "Seifeddine", "Rami", "Fares", "Zied", "Slim",
             "Mourad", "Khaled", "Tarek", "Wassim", "Firas", "Hatem", "Moez", "Raouf", "Lotfi", "Imed", "Habib",
             "Mokhtar", "Noureddine", "Chokri", "Riadh", "Adel", "Hedi", "Yassine", "Omar", "Iheb", "Marwen", "Achraf"]
PRENOMS_F = ["Fatma", "Amira", "Ines", "Sarra", "Mariem", "Nour", "Rania", "Yasmine", "Salma", "Asma", "Hela",
             "Olfa", "Sonia", "Leila", "Rim", "Emna", "Wafa", "Nesrine", "Khadija", "Aicha", "Sana", "Imen", "Hanen",
             "Dorra", "Syrine", "Chaima", "Ons", "Eya", "Malek", "Najet", "Samia", "Monia", "Zeineb", "Houda",
             "Lamia", "Afef", "Nadia", "Raja", "Souad", "Mouna", "Hajer", "Rahma"]
NOMS = ["Ben Ali", "Trabelsi", "Gharbi", "Hammami", "Jebali", "Ben Salah", "Ayari", "Mansouri", "Bouazizi",
        "Chaabane", "Dridi", "Ferchichi", "Hamdi", "Jaziri", "Karray", "Ksouri", "Mabrouk", "Mejri", "Nasri",
        "Ouertani", "Rekik", "Saidi", "Sassi", "Tlili", "Zouari", "Baccouche", "Belhadj", "Ben Amor", "Ben Youssef",
        "Bouslama", "Cherif", "Dhaouadi", "Elloumi", "Fourati", "Guesmi", "Haddad", "Jlassi", "Kammoun", "Labidi",
        "Masmoudi", "Mzoughi", "Riahi", "Sellami", "Smaoui", "Turki", "Yahyaoui", "Zribi", "Abidi", "Arfaoui",
        "Bouzid", "Chebbi", "Daoud", "Ghannouchi", "Hachicha", "Khelifi", "Laabidi", "Marzouki", "Neji", "Omrani",
        "Romdhane", "Ben Hassen", "Bouaziz", "Chouchane", "Dammak", "Feki", "Gargouri", "Jemai", "Kefi", "Mestiri",
        "Nouira", "Sghaier", "Toumi", "Zghal", "Ben Mansour", "Boukadida", "Ellouze", "Frikha", "Hmida"]

# nationalité : (poids, noms, prénoms M, prénoms F, villes [(ville, cp)], indicatif, longueur numéro, préfixe)
ETRANGERS = {
    "FR": (30, ["Martin", "Bernard", "Dubois", "Durand", "Lefebvre", "Moreau", "Laurent", "Garnier"],
           ["Jean", "Pierre", "Nicolas", "Thomas", "Julien"], ["Marie", "Sophie", "Claire", "Camille", "Julie"],
           [("Paris", "75011"), ("Lyon", "69003"), ("Marseille", "13001")], "33", 9, "6"),
    "DZ": (20, ["Benali", "Bouzidi", "Belkacem", "Messaoudi", "Hadj"], ["Karim", "Sofiane", "Rachid", "Nassim"],
           ["Amina", "Lynda", "Nawel", "Sabrina"], [("Alger", "16000"), ("Annaba", "23000")], "213", 9, "5"),
    "LY": (20, ["Al Mabrouk", "Ben Omran", "Zway", "Al Fituri"], ["Abdallah", "Mustafa", "Salem", "Ibrahim"],
           ["Hana", "Mabruka", "Huda", "Salma"], [("Tripoli", "21861"), ("Benghazi", "21862")], "218", 9, "9"),
    "IT": (10, ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi"], ["Marco", "Luca", "Giovanni", "Andrea"],
           ["Giulia", "Francesca", "Chiara", "Sara"], [("Milano", "20121"), ("Roma", "00184")], "39", 10, "3"),
    "DE": (5, ["Müller", "Schmidt", "Schneider", "Fischer"], ["Hans", "Lukas", "Felix", "Jonas"],
           ["Anna", "Lena", "Laura", "Mia"], [("Berlin", "10115"), ("München", "80331")], "49", 11, "15"),
    "US": (8, ["Smith", "Johnson", "Williams", "Brown", "Davis"], ["John", "Michael", "David", "James"],
           ["Emily", "Jessica", "Sarah", "Ashley"], [("New York", "10001"), ("Boston", "02108")], "1", 10, "6"),
    "MA": (7, ["El Amrani", "Bennani", "Alaoui", "Tazi"], ["Youssef", "Hicham", "Rachid", "Mehdi"],
           ["Fatima Zahra", "Khadija", "Salma", "Imane"], [("Casablanca", "20000"), ("Rabat", "10000")], "212", 9, "6"),
}
# Pays de résidence des Tunisiens résidant à l'étranger (TRE)
TRE_PAYS = {"FR": [("Paris", "75019"), ("Marseille", "13003")], "IT": [("Milano", "20125")],
            "DE": [("Frankfurt", "60311")], "CA": [("Montréal", "H2X1Y4")]}
TRE_TEL = {"FR": ("33", 9, "6"), "IT": ("39", 10, "3"), "DE": ("49", 11, "15"), "CA": ("1", 10, "5")}

RUES = ["Rue de la Liberté", "Avenue Habib Bourguiba", "Rue Ibn Khaldoun", "Avenue de Carthage", "Rue de Marseille",
        "Avenue Hédi Chaker", "Rue Farhat Hached", "Avenue de la République", "Rue Mongi Slim", "Rue Ali Belhouane",
        "Avenue Taieb Mhiri", "Rue de Palestine", "Avenue Mohamed V", "Rue Tahar Sfar", "Route de Gabès",
        "Route de Tunis", "Rue Abou El Kacem Chebbi", "Avenue de l'Environnement", "Rue du Lac Léman",
        "Rue Ibn Sina", "Avenue Ali Belhouane", "Rue Hannibal"]

PROFESSIONS = ["Ingénieur", "Enseignant", "Médecin", "Commerçant", "Fonctionnaire", "Étudiant", "Retraité",
               "Comptable", "Technicien", "Infirmier", "Avocat", "Agriculteur", "Artisan", "Chauffeur", "Cadre",
               "Employé", "Pharmacien", "Architecte", "Sans emploi", "Ouvrier", "Gérant"]
PROFESSIONS_PRO = ["Commerçant", "Artisan", "Médecin", "Avocat", "Pharmacien", "Architecte", "Expert-comptable"]

ACTIVITES = ["Distribution", "Import Export", "Industries", "Services", "Transport", "Bâtiment", "Agro",
             "Textile", "Informatique", "Conseil", "Négoce", "Tourisme", "Logistique", "Immobilier"]
FORMES = ["SARL", "SA", "SUARL"]

DOMAINES_EMAIL = ["gmail.com", "yahoo.fr", "hotmail.com", "topnet.tn", "outlook.com", "gnet.tn", "planet.tn"]
DOMAINES_JETABLES = ["yopmail.com", "mailinator.com", "tempmail.com"]

VARIANTES_PRENOM = {"Mohamed": "Mohammed", "Ahmed": "Ahmad", "Youssef": "Youssouf", "Fatma": "Fatima",
                    "Mariem": "Meriem", "Aicha": "Aïcha", "Khaled": "Khalid", "Amine": "Lamine",
                    "Seifeddine": "Seif Eddine", "Noureddine": "Nour Eddine", "Hedi": "Hadi", "Sarra": "Sara"}
