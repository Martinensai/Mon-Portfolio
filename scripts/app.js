/**
 * ==========================================================================
 * APPLICATION LOGIC & NAVIGATION - MARTIN AHOUETOGNON PORTFOLIOS
 * ==========================================================================
 */

const ProjectDatabase = {
  // DATA SCIENCE (3 Projets)
  "ds-01": {
    domain: "data-science",
    badge: "Quant & Modélisation IRB",
    title: "Modélisation Risque de Crédit IRB — Portefeuille Retail (Bâle III)",
    subtitle: "Périmètre Retail (30 000 clients UCI) · PD (WoE & GBDT calibré), LGD (Random Forest & GBDT), EAD/CCF & RWA Vasicek",
    summary: "Contexte : sous l'approche IRB Avancée de Bâle III, une banque estime ses propres paramètres de risque (PD, LGD, EAD) pour calculer son capital réglementaire (RWA). Périmètre : portefeuille Retail de particuliers (30 000 emprunteurs réels issus du dataset UCI / OpenML Credit Default, taux de défaut 22.12 %, split 22 500 train / 7 500 test). La PD est modélisée sur le défaut réel observé (Scorecard WoE + Régression Logistique et GBDT calibré isotonique) ; la LGD (Random Forest & Gradient Boosting) et l'EAD (CCF) sont calibrées sur le comportement réel d'utilisation et de remboursement.",
    highlights: [
      "Périmètre & Données : 30 000 clients Retail (UCI Credit Default), formule Vasicek Retail (corrélation R ∈ [3%, 16%], confiance 99.9%)",
      "Modèles PD : Scorecard WoE/IV + Logistique (AUC 0.7693) et GBDT calibré isotonique (AUC 0.7833, Gini 0.5667, Brier 0.1341)",
      "Modèles LGD & EAD : Random Forest (RMSE 0.1832, R² 0.4222) vs Gradient Boosting (RMSE 0.1834) et régression CCF (MAE 0.0496)",
      "Moteur RWA & Stress Test : RWA portefeuille test 473.5M (+22.37% sous choc 1.5x PD & +10% LGD) sous dashboard Streamlit"
    ],
    techStack: ["Python", "Scikit-Learn", "LightGBM", "WoE / IV", "Basel III Vasicek", "Streamlit", "Plotly", "PyTest"],
    repoPath: "https://github.com/Martinensai/credit-risk-irb-basel3",
    codeSnippet: `# Installation, entraînement (30k dossiers) et lancement du dashboard Bâle III
git clone https://github.com/Martinensai/credit-risk-irb-basel3.git
cd credit-risk-irb-basel3
pip install -r requirements.txt
python -m src.pipeline
streamlit run app/dashboard.py`
  },
  "ds-02": {
    domain: "data-science",
    badge: "GenAI & NLP Juridique",
    title: "DocuExtract AI — Moteur RAG Juridique & Financier avec OCR",
    subtitle: "Auto-téléchargement, Extraction PyMuPDF/OCR, Retrieval Hybride (ChromaDB + BM25 + RRF) & Gemini 3.5",
    summary: "Application RAG (Retrieval-Augmented Generation) complète pour interroger des décrets, lois, arrêtés et documents réglementaires. Lorsqu'un utilisateur pose une question sur un document absent en local, le moteur le télécharge automatiquement depuis sgg.gouv.bj, extrait le texte (PyMuPDF natif ou OpenCV + Tesseract OCR si scanné), découpe par articles avec suivi des pages, indexe dans ChromaDB + BM25 et génère une réponse sourcée via Gemini 3.5 Flash-Lite.",
    highlights: [
      "Utilisation UI : lancer `streamlit run src/chatbot/app.py`, choisir un type/numéro (ex: decret 2025-652) et poser sa question directement",
      "Utilisation API : lancer `uvicorn src.api.main:app --port 8000` puis appeler `POST /ask` avec la question et la référence du document",
      "Retrieval Hybride : fusion Reciprocal Rank Fusion (RRF) entre similarité cosinus (ChromaDB) et recherche lexicale (BM25Okapi)",
      "Traçabilité complète : chaque réponse affiche les passages sources extraits, l'article, la page et les scores RRF / Dense / BM25"
    ],
    techStack: ["Python", "Google Gemini", "ChromaDB", "BM25", "PyMuPDF", "Tesseract OCR", "FastAPI", "Streamlit"],
    repoPath: "https://github.com/Martinensai/doc-extract-ai",
    codeSnippet: `# Installation et lancement rapide de DocuExtract AI
git clone https://github.com/Martinensai/doc-extract-ai.git
cd doc-extract-ai
python -m venv .venv && .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.template .env   # Ajouter GEMINI_API_KEY

# Lancer l'interface Streamlit (ou l'API FastAPI)
streamlit run src/chatbot/app.py
uvicorn src.api.main:app --host 0.0.0.0 --port 8000`
  },
  "ds-03": {
    domain: "data-science",
    badge: "Deep Learning & Fraude",
    title: "Détection de Fraude Bancaire par Deep Learning (PyTorch)",
    subtitle: "Autoencoder Non Supervisé + Residual Tabular MLP (Focal Loss) sur 284 807 transactions réelles",
    summary: "Contexte : face au déséquilibre extrême des fraudes par carte bancaire (0.172 % sur 284 807 transactions européennes réelles — ULB Credit Card Fraud) et aux fraudes inédites, ce projet combine deux architectures PyTorch : un Autoencoder profond entraîné exclusivement sur les flux légitimes (détection par erreur de reconstruction MSE) et un Residual Tabular MLP optimisé par Focal Loss (α=0.75, γ=2.0).",
    highlights: [
      "Dataset réel : 284 807 transactions (193 668 train / 34 177 val / 56 962 test dont 98 fraudes), encodage cyclique & RobustScaler",
      "Autoencoder PyTorch non supervisé : ROC-AUC 0.9613, Recall @ Top 0.5% alertes = 81.63 % sans étiquettes de fraude",
      "ResNet Tabular MLP (Focal Loss) & Ensemble Hybride : PR-AUC 0.8702, ROC-AUC 0.9760, F1-Score 0.8556, Recall@0.5% = 89.8 %",
      "Dashboard Streamlit : visualisation MSE / scores et simulateur de seuil avec calcul des économies nettes (5 658 € sur test set)"
    ],
    techStack: ["Python", "PyTorch", "Autoencoder", "ResNet MLP", "Focal Loss", "Scikit-Learn", "Streamlit", "PyTest"],
    repoPath: "https://github.com/Martinensai/fraud-detection-deep-learning",
    codeSnippet: `# Installation, entraînement PyTorch (284k transactions) et lancement du dashboard
git clone https://github.com/Martinensai/fraud-detection-deep-learning.git
cd fraud-detection-deep-learning
pip install -r requirements.txt
python -m src.train
streamlit run app/dashboard.py`
  },

  // DATA ENGINEERING (2 Projets)
  "de-01": {
    domain: "data-engineering",
    badge: "Orchestration & Lakehouse",
    title: "Pipeline e-commerce avec Airflow, dbt et Databricks",
    subtitle: "AWS S3, Delta Lake et transformations incrémentales jusqu'à la couche Gold",
    summary: "Pipeline de données orchestré quotidiennement par Apache Airflow. Les lots CSV synthétiques sont déposés dans S3 puis chargés de façon idempotente dans des tables Delta Bronze. dbt construit le dernier état des commandes, historise les évolutions clients en SCD Type 2 et produit un agrégat quotidien des ventes terminées.",
    highlights: [
      "Orchestration des étapes d'envoi S3, ingestion Databricks, snapshots et contrôles dbt",
      "Chargement Bronze idempotent avec MERGE sur les clés d'événements",
      "Modèle des commandes incrémental avec MERGE et dédoublonnage par date de mise à jour",
      "Historisation SCD Type 2 des clients et table Gold des ventes journalières"
    ],
    techStack: ["Apache Airflow", "AWS S3", "Databricks SDK", "dbt-databricks", "Delta Lake", "Docker Compose"],
    repoPath: "https://github.com/Martinensai/airflow-dbt-databricks-ecommerce",
    codeSnippet: `# Chaîne orchestrée dans ecommerce_pipeline_dag.py
task_upload_s3 >> task_ingest_bronze >> task_health_check
task_health_check >> task_dbt_snapshot >> task_dbt_run >> task_dbt_test`
  },

  "de-02": {
    domain: "data-engineering",
    badge: "MLOps & Microservices",
    title: "Industrialisation MLOps d'un Modèle de Scoring (FastAPI, Docker & CI/CD)",
    subtitle: "Entraînement calibré sur un jeu public, suivi MLflow, API de scoring, métriques Prometheus et CI/CD",
    summary: "Projet de démonstration de bout en bout sur le jeu UCI de défaut de paiement : comparaison et calibration de modèles, séparation train/validation/test, API FastAPI, conteneur Docker, suivi MLflow et métriques Prometheus. Les attributs démographiques sont exclus du modèle et réservés à l’audit hors ligne.",
    highlights: [
      "Jeu UCI documenté, avec téléchargement reproductible et empreinte du modèle",
      "Comparaison de régression logistique et forêt aléatoire, calibration et test tenu à l’écart",
      "Test holdout : ROC-AUC 0,7751, Average Precision 0,5480 et Brier score 0,1361",
      "Au seuil expérimental de 0,25 : précision 0,5006 et rappel 0,5976",
      "Attributs sensibles exclus des entrées d’inférence et rapport d’audit par groupes",
      "API FastAPI, image Docker non-root, CI, MLflow et métriques Prometheus"
    ],
    techStack: ["Python", "scikit-learn", "MLflow", "FastAPI", "Docker", "Prometheus", "GitHub Actions"],
    repoPath: "https://github.com/Martinensai/mlops-credit-scoring-api",
    codeSnippet: `# API de scoring; les données démographiques sont rejetées
@app.post("/api/v1/score", response_model=ScoreResponse)
def score_applicant(application: CreditApplication, request: Request):
    probability = float(model.predict_proba(pd.DataFrame([application.model_features()]))[0, 1])
    return ScoreResponse(probability_default_next_month=probability, model_version=metadata["model_version"])`
  },
  // DATA ANALYST (5 Projets)
  "da-01": {
    domain: "data-analyst",
    badge: "BI Financière & Dataviz",
    title: "Dashboard Interactif de Suivi du Risque de Crédit & Stress-Testing",
    subtitle: "Application Streamlit/Plotly de surveillance des NPL, matrices de migration et simulation macro",
    summary: "Application web d'aide à la décision pour comités de risques et directions financières. Permet de piloter dynamiquement les encours bancaires, de visualiser la migration des notes de crédit d'un trimestre à l'autre et de simuler des chocs macroéconomiques (hausse du chômage, des taux BCE) avec recalcul instantané des provisions IFRS 9.",
    highlights: [
      "Visualisations dynamiques multi-angles (heatmaps de transition, distributions de scores)",
      "Simulateur de sensibilité macroéconomique réactif recalculant les provisions IFRS 9",
      "Filtres croisés par maturité, segment d'activité et type de contrepartie",
      "Exportation instantanée des synthèses exécutives et métriques NPL"
    ],
    techStack: ["Streamlit", "Plotly", "Python", "Pandas", "IFRS 9 Provisions", "Risk Analytics"],
    repoPath: "github-repos/data-analyst/01-credit-risk-monitoring-dashboard/README.md",
    codeSnippet: `# Calcul des provisions IFRS 9 sous scénario de stress
def compute_stressed_provisions(df, rate_shock, unemp_shock):
    df_stressed = df.copy()
    elasticity_factor = 1 + (rate_shock * 0.25 + unemp_shock * 0.35)
    df_stressed['stressed_pd'] = np.clip(df_stressed['base_pd'] * elasticity_factor, 0, 1)
    df_stressed['ecl_stage1_2'] = df_stressed['stressed_pd'] * df_stressed['lgd'] * df_stressed['exposure']
    return df_stressed.groupby('segment')['ecl_stage1_2'].sum()`
  },
  "da-02": {
    domain: "data-analyst",
    badge: "SQL Avancé & CRM Analytics",
    title: "Analyse de Cohorte et Segmentation Client RFM Avancée",
    subtitle: "Requêtes SQL complexes (Window functions, CTEs), clustering RFM et réduction de l'attrition",
    summary: "Étude quantitative approfondie des dynamiques de fidélisation et de churn client. Combine des requêtes SQL de haut niveau pour construire les matrices de rétention triangulaires par cohorte mensuelle et une segmentation RFM (Récence, Fréquence, Montant) sous Python pour activer des stratégies marketing chirurgicales.",
    highlights: [
      "Identification de la chute critique de rétention à M+1 (-42% de réachat sans relance)",
      "Segmentation RFM en 5 classes distinguant les 'Champions' (61.8% du CA) des 'Dormants'",
      "Modélisation du churn prédictif apportant un gain de rétention estimé à +18.4%",
      "Requêtes SQL standardisées compatibles PostgreSQL et BigQuery"
    ],
    techStack: ["SQL Avancé (PostgreSQL / BigQuery)", "Pandas", "Seaborn", "RFM Scoring", "Matplotlib"],
    repoPath: "github-repos/data-analyst/02-cohort-analysis-rfm-segmentation/README.md",
    codeSnippet: `-- Requête SQL de fenêtrage RFM (Quintiles)
SELECT 
    customer_id,
    recency_days,
    frequency_orders,
    monetary_total,
    NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency_orders ASC) AS f_score,
    NTILE(5) OVER (ORDER BY monetary_total ASC) AS m_score
FROM customer_aggregates;`
  },
  "da-03": {
    domain: "data-analyst",
    badge: "Économétrie Spatiale & Agro",
    title: "Analyse de l'Impact Climatique sur les Rendements Agricoles (Bénin)",
    subtitle: "EDA croisant réanalyses météo (ERA5/CHIRPS) et statistiques de terrain avec cartes Folium",
    summary: "Valorisation de mon expérience à la Direction de l'Agriculture et de ma formation d'Ingénieur Statisticien Économiste (ENEAM). Ce projet croise séries chronologiques climatiques et rendements de cultures vivrières pour identifier les départements vulnérables et estimer l'élasticité marginale du rendement aux canicules.",
    highlights: [
      "Cartographie choroplèthe interactive (Folium / GeoJSON) avec filtres de criticité",
      "Mise en évidence de l'impact des séquences de jours secs (CDD) durant la floraison",
      "Économétrie sur données de panel avec effets fixes régionaux et temporels",
      "Recommandations d'étalonnage pour des programmes d'assurance indicielle agricole"
    ],
    techStack: ["GeoPandas", "Folium", "Plotly", "Python", "Économétrie de Panel", "Bénin Agriculture Data"],
    repoPath: "github-repos/data-analyst/03-climate-agriculture-impact-analysis/README.md",
    codeSnippet: `# Création de carte choroplèthe interactive Folium
m = folium.Map(location=[9.3077, 2.3158], zoom_start=7, tiles="CartoDB dark_matter")
folium.Choropleth(
    geo_data=benin_departments_geojson,
    data=df_vulnerability,
    columns=['department_code', 'vulnerability_index'],
    key_on='feature.properties.code',
    fill_color='YlOrRd',
    legend_name='Indice de Vulnérabilité Climatique Agricole'
).add_to(m)`
  },
  "da-04": {
    domain: "data-analyst",
    badge: "Web Scraping & Économétrie",
    title: "Web Scraping et Analyse du Marché Immobilier Résidentiel",
    subtitle: "Collecte automatisée d'annonces, modélisation de rentabilité locative et enrichissement OpenStreetMap",
    summary: "Étude statistique du marché immobilier résidentiel combinant collecte par web scraping éthique (BeautifulSoup, Playwright), nettoyage statistique et modélisation de rentabilité brute/nette. Intègre les distances aux transports publics via l'API Overpass pour modéliser le prix hédonique au m².",
    highlights: [
      "Extraction et déduplication de plus de 15 000 annonces immobilières",
      "Calcul des primes d'accessibilité (+8.7% de surcote à < 5 min d'une station de métro)",
      "Évaluation de la décote moyenne des passoires thermiques (DPE F/G : -14.2%)",
      "Dashboard interactif de simulation d'amortissement d'emprunt et de cash-flow locatif"
    ],
    techStack: ["Python", "BeautifulSoup / Playwright", "Plotly", "OpenStreetMap API", "Pandas", "Régression Hédonique"],
    repoPath: "github-repos/data-analyst/04-real-estate-scraping-market-analysis/README.md",
    codeSnippet: `# Calcul du rendement locatif brut et prime de transport
df['rentabilite_brute'] = (df['loyer_mensuel_estime'] * 12) / df['prix_acquisition'] * 100
hedonic_model = smf.ols('prix_m2 ~ surface + C(dpe) + distance_metro_minutes + C(arrondissement)', data=df).fit()`
  },
  "da-05": {
    domain: "data-analyst",
    badge: "Power BI Desktop & DAX",
    title: "Tableau de Bord Exécutif Power BI : Ventes & Commandes Annulées",
    subtitle: "Schéma en étoile à 5 tables, mesures DAX optimisées et diagnostic d'attrition opérationnelle",
    summary: "Conception complète d'un rapport décisionnel sous Microsoft Power BI Desktop pour optimiser le pilotage des ventes omnicanales et réduire les pertes de conversion liées aux commandes annulées. Le projet repose sur une modélisation relationnelle rigoureuse en schéma en étoile (tables de faits et dimensions) et un jeu complet de mesures DAX en thème sombre ergonomique (#181535).",
    highlights: [
      "Double perspective analytique : Pilotage de la croissance du CA vs Diagnostic causal des commandes annulées",
      "Architecture relationnelle en étoile (vente, client, produit, region, mesures)",
      "KPIs stratégiques : Chiffre d'Affaires, Quantités vendues, Panier Moyen (AOV) et Taux d'annulation (%)",
      "Navigation ergonomique sur thème sombre (#181535) avec infobulle dynamique par région",
      "Fichier source .PBIX directement téléchargeable pour audit technique sous Power BI Desktop"
    ],
    techStack: ["Microsoft Power BI Desktop", "DAX Avancé", "Modélisation Star Schema", "Business Intelligence", "Retail Analytics", "Infobulle Dynamique"],
    repoPath: "github-repos/data-analyst/05-powerbi-sales-performance/README.md",
    pbixPath: "projet_sales.pbix",
    images: [
      {
        badge: "Page 1 : Ventes",
        title: "Tableau de Bord Ventes & Performance Commerciale",
        url: "assets/powerbi/page_ventes.jpg",
        description: "Suivi mensuel du CA et des volumes, répartition du CA par catégorie de produits (donut chart) et classement régional."
      },
      {
        badge: "Page 2 : Annulations",
        title: "Diagnostic des Commandes Annulées & Pertes",
        url: "assets/powerbi/page_commandes_annulees.jpg",
        description: "Analyse du pourcentage d'annulation par région, treemap par catégorie de produits, courbe de tendance et ribbon chart."
      }
    ],
    codeSnippet: `-- Mesures DAX clés créées dans le rapport projet_sales.pbix
Total Ventes = SUM(vente[TotalPrice])
Quantité vendue = SUM(vente[Quantity])
Nombre de commande = DISTINCTCOUNT(vente[Id order])
Commande moyenne = DIVIDE([Total Ventes], [Nombre de commande], 0)

-- Analyse des défaillances et pertes de conversion
Total de commandes annulées = 
    CALCULATE([Nombre de commande], vente[OrderStatus] = "Annulé")

Montant commandes annulées = 
    CALCULATE([Total Ventes], vente[OrderStatus] = "Annulé")

Pourcentage de commandes annulées = 
    DIVIDE([Total de commandes annulées], [Nombre de commande], 0)`
  }
};

const App = {
  activeView: 'hub',

  init() {
    this.setupNavigation();
    this.setupModals();
    this.setupViewSwitching();
    this.handleInitialHash();

    // Init interactive simulators
    if (window.Simulators) {
      window.Simulators.initCreditRiskSimulator();
      window.Simulators.initAnalystSimulator();
    }
  },

  setupNavigation() {
    const navLinks = document.querySelectorAll('.nav-link[data-target]');
    navLinks.forEach(link => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const target = link.getAttribute('data-target');
        this.navigateTo(target);
      });
    });

    // Domain card CTAs in the Hero
    const exploreButtons = document.querySelectorAll('[data-explore-target]');
    exploreButtons.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const target = btn.getAttribute('data-explore-target');
        this.navigateTo(target);
      });
    });
  },

  navigateTo(viewId) {
    this.activeView = viewId;
    window.location.hash = viewId;

    // Hide all views
    const allViews = document.querySelectorAll('.domain-view');
    allViews.forEach(v => v.classList.remove('active'));

    // Show target view
    const targetView = document.getElementById(`view-${viewId}`);
    if (targetView) {
      targetView.classList.add('active');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    // Update nav links styling
    const navLinks = document.querySelectorAll('.nav-link[data-target]');
    navLinks.forEach(link => {
      link.classList.remove('active', 'active-ds', 'active-de', 'active-da');
      if (link.getAttribute('data-target') === viewId) {
        if (viewId === 'data-science') link.classList.add('active-ds');
        else if (viewId === 'data-engineering') link.classList.add('active-de');
        else if (viewId === 'data-analyst') link.classList.add('active-da');
        else link.classList.add('active');
      }
    });
  },

  handleInitialHash() {
    const hash = window.location.hash.replace('#', '');
    if (hash && ['hub', 'data-science', 'data-engineering', 'data-analyst', 'about'].includes(hash)) {
      this.navigateTo(hash);
    } else {
      this.navigateTo('hub');
    }
  },

  setupViewSwitching() {
    window.addEventListener('hashchange', () => {
      const hash = window.location.hash.replace('#', '');
      if (hash && hash !== this.activeView) {
        this.navigateTo(hash);
      }
    });
  },

  setupModals() {
    const modalOverlay = document.getElementById('project-modal');
    const closeBtn = document.getElementById('modal-close-btn');

    if (!modalOverlay) return;

    // Close listeners
    if (closeBtn) closeBtn.addEventListener('click', () => this.closeModal());
    modalOverlay.addEventListener('click', (e) => {
      if (e.target === modalOverlay) this.closeModal();
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && modalOverlay.classList.contains('open')) {
        this.closeModal();
      }
    });

    // Delegate click on project detail buttons
    document.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-project-id]');
      if (btn) {
        e.preventDefault();
        const projId = btn.getAttribute('data-project-id');
        this.openProjectModal(projId);
      }
    });
  },

  openProjectModal(projectId) {
    const project = ProjectDatabase[projectId];
    if (!project) return;

    const modal = document.getElementById('project-modal');
    document.getElementById('modal-title').textContent = project.title;
    document.getElementById('modal-subtitle').textContent = project.subtitle;
    document.getElementById('modal-badge').textContent = project.badge;
    document.getElementById('modal-summary').textContent = project.summary;

    // Highlights list
    const highlightsContainer = document.getElementById('modal-highlights');
    highlightsContainer.innerHTML = '';
    project.highlights.forEach(item => {
      const li = document.createElement('li');
      li.style.marginBottom = '0.5rem';
      li.innerHTML = `<strong>•</strong> ${item}`;
      highlightsContainer.appendChild(li);
    });

    // Tech stack tags
    const tagsContainer = document.getElementById('modal-tags');
    tagsContainer.innerHTML = '';
    project.techStack.forEach(t => {
      const span = document.createElement('span');
      span.className = 'skill-tag';
      span.textContent = t;
      tagsContainer.appendChild(span);
    });

    // Gallery / Visual Previews
    const gallerySection = document.getElementById('modal-gallery-section');
    const galleryContainer = document.getElementById('modal-gallery');
    if (galleryContainer && project.images && project.images.length > 0) {
      galleryContainer.innerHTML = '';
      project.images.forEach((img, idx) => {
        const card = document.createElement('div');
        card.className = 'gallery-card';
        card.innerHTML = `
          <div class="gallery-card-img-wrapper" title="Cliquer pour afficher l'image en grand format">
            <span class="gallery-card-badge">${img.badge || ('Vue ' + (idx + 1))}</span>
            <img src="${img.url}" alt="${img.title}" class="gallery-card-img" loading="lazy" />
          </div>
          <div class="gallery-card-body">
            <div class="gallery-card-title">${img.title}</div>
            <p class="gallery-card-desc">${img.description}</p>
          </div>
        `;
        card.querySelector('.gallery-card-img-wrapper').addEventListener('click', () => {
          window.open(img.url, '_blank');
        });
        galleryContainer.appendChild(card);
      });
      if (gallerySection) gallerySection.style.display = 'block';
    } else {
      if (gallerySection) gallerySection.style.display = 'none';
    }

    // Code snippet
    const codeElem = document.getElementById('modal-code');
    if (codeElem) codeElem.textContent = project.codeSnippet;

    // Direct Download PBIX button
    const downloadPbixBtn = document.getElementById('modal-download-pbix');
    if (downloadPbixBtn) {
      if (project.pbixPath) {
        downloadPbixBtn.href = project.pbixPath;
        downloadPbixBtn.setAttribute('download', project.pbixPath.split('/').pop());
        downloadPbixBtn.style.display = 'inline-flex';
        downloadPbixBtn.textContent = `📥 Télécharger ${project.pbixPath.split('/').pop()}`;
      } else {
        downloadPbixBtn.style.display = 'none';
      }
    }

    // GitHub Repo Link
    const repoBtn = document.getElementById('modal-repo-link');
    if (repoBtn) {
      repoBtn.href = project.repoPath;
      if (project.repoPath.startsWith('http')) {
        repoBtn.textContent = `Voir le projet sur GitHub (${project.repoPath.split('/').pop()})`;
      } else {
        repoBtn.textContent = `Consulter le README du Repo (${project.repoPath.split('/')[1]})`;
      }
    }

    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
  },

  closeModal() {
    const modal = document.getElementById('project-modal');
    if (modal) {
      modal.classList.remove('open');
      document.body.style.overflow = '';
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  App.init();
});
