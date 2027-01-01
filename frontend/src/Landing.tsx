type Props = { onLogin: () => void; onRegister: () => void; onGuest: () => void };

const STEPS = [
  { n: "1", t: "Dites ce qui se passe", d: "Parlez ou écrivez, en français, en arabe ou en darija. Un message court suffit, même paniqué." },
  { n: "2", t: "Appelez les secours", d: "Les numéros 141, 15 et 112 s'affichent dès le premier message. Mettez l'appel en haut-parleur : Najda continue de vous guider." },
  { n: "3", t: "Suivez une consigne à la fois", d: "Chaque geste vient d'une fiche de protocole reconnue, restituée étape par étape, sans reformulation." },
];

const FEATURES = [
  { t: "La voix d'abord", d: "Les mains prises ? Touchez le micro et parlez. Najda vous répond à voix haute." },
  { t: "Français, arabe, darija", d: "Comprend et répond dans votre langue, avec l'écriture de droite à gauche gérée." },
  { t: "Aucune consigne inventée", d: "L'IA comprend votre message. Les gestes viennent d'une base de protocoles, jamais du modèle de langage." },
  { t: "Votre position à dicter", d: "Les coordonnées GPS s'affichent dès l'ouverture, prêtes à être lues au régulateur du SAMU." },
  { t: "Un bilan à lire au médecin", d: "Conscience, respiration, circonstances : le résumé que vous lirez à l'équipe qui arrive." },
  { t: "Numéros toujours affichés", d: "Même si l'IA est indisponible, 141, 15 et 112 restent à un appui." },
];

function Numbers() {
  return (
    <nav className="sos" aria-label="Numéros d'urgence">
      <a href="tel:141"><b>141</b><span>SAMU</span></a>
      <a href="tel:15"><b>15</b><span>Prot. civile</span></a>
      <a href="tel:112"><b>112</b><span>Mobile</span></a>
    </nav>
  );
}

export default function Landing({ onLogin, onRegister, onGuest }: Props) {
  return (
    <div className="landing">
      <header className="l-top">
        <div className="l-wrap l-top-in">
          <div className="brand">
            <span className="brand-ar" lang="ar">نجدة</span>
            <span className="brand-fr">Najda</span>
          </div>
          <nav className="l-nav" aria-label="Sections">
            <a href="#comment">Comment ça marche</a>
            <a href="#pourquoi">Pourquoi Najda</a>
          </nav>
          <Numbers />
          <button className="btn-top" onClick={onLogin}>Connexion</button>
        </div>
      </header>

      <main>
        <section className="l-wrap hero">
          <div className="hero-text">
            <p className="eyebrow">
              <span>Assistant de premiers secours</span>
              <span lang="ar" dir="rtl">مساعدك في الإسعافات الأولية</span>
            </p>
            <h1>Quand chaque minute compte, <em>Najda</em> vous guide.</h1>
            <p className="lead">
              Dites ou écrivez la situation. Najda vous aide à joindre les bons secours, puis vous guide une consigne
              courte à la fois, pendant l'attente de l'équipe médicale.
            </p>
            <div className="cta">
              <button className="btn btn-red" onClick={onGuest}>Demander de l'aide maintenant</button>
              <button className="btn btn-ghost" onClick={onRegister}>Créer un compte</button>
            </div>
            <p className="small">
              Aucun compte nécessaire en cas d'urgence. Déjà inscrit ?{" "}
              <button className="link" onClick={onLogin}>Se connecter</button>
            </p>
          </div>

          <div className="stage" aria-hidden="true">
            <span className="disc"><i /><i /></span>
            <div className="phone">
              <div className="phone-top">
                <span><span lang="ar">نجدة</span> Najda</span>
                <span className="pills"><i>141</i><i>15</i><i>112</i></span>
              </div>
              <div className="phone-body">
                <p className="m-alert">Appelez le 141, le 15 ou le 112 et mettez l'appel en haut-parleur.</p>
                <p className="m-user">Il ne répond plus</p>
                <p className="m-bot"><b>Inconscience</b>La personne respire-t-elle ?</p>
                <p className="m-chips"><span>Oui</span><span>Non</span></p>
              </div>
              <div className="phone-dock"><span className="m-orb"><i /></span></div>
            </div>
            <svg className="pulse" viewBox="0 0 400 100" preserveAspectRatio="none">
              <path d="M0 60 H120 L150 60 L172 22 L196 98 L222 4 L246 82 L268 60 H400" />
            </svg>
          </div>
        </section>

        <section id="comment" className="l-sec">
          <div className="l-wrap">
            <h2>Trois gestes, dans cet ordre</h2>
            <div className="steps">
              {STEPS.map((s) => (
                <article key={s.n} className="step">
                  <b>{s.n}</b>
                  <h3>{s.t}</h3>
                  <p>{s.d}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="pourquoi" className="l-sec alt">
          <div className="l-wrap">
            <h2>Conçu pour quelqu'un qui panique</h2>
            <div className="features">
              {FEATURES.map((f, i) => (
                <article key={f.t}>
                  <span>{String(i + 1).padStart(2, "0")}</span>
                  <h3>{f.t}</h3>
                  <p>{f.d}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="band">
          <div className="l-wrap">
            <h2>Najda ne remplace pas les secours.</h2>
            <p>En cas d'urgence vitale, appelez d'abord. Najda vous accompagne pendant l'appel.</p>
            <div className="big-sos">
              <a href="tel:141"><b>141</b>SAMU</a>
              <a href="tel:15"><b>15</b>Protection civile</a>
              <a href="tel:112"><b>112</b>Depuis un mobile</a>
            </div>
          </div>
        </section>

        <section className="l-sec final">
          <div className="l-wrap">
            <h2>Gardez-le à portée de main</h2>
            <p>Créez un compte pour retrouver vos conversations et vos bilans, ou utilisez Najda sans inscription.</p>
            <div className="cta center">
              <button className="btn btn-teal" onClick={onRegister}>Créer un compte</button>
              <button className="btn btn-ghost" onClick={onLogin}>Se connecter</button>
              <button className="btn btn-ghost" onClick={onGuest}>Continuer sans compte</button>
            </div>
          </div>
        </section>
      </main>

      <footer className="l-foot">
        <div className="l-wrap">
          Projet universitaire de traitement automatique du langage naturel, ENSA Tanger. Prototype en cours de
          développement : il ne remplace ni un professionnel de santé ni les services d'urgence.
        </div>
      </footer>
    </div>
  );
}
