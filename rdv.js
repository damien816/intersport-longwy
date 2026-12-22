/* Prise de rendez-vous en ligne (atelier vélo, cessions d'armes). Mêmes agendas que le standard téléphonique.
   Lien direct sans donnée personnelle : ?prestation=pneu&debut=2026-12-28T10:00#rendez-vous */
(function () {
  var API = 'https://script.google.com/macros/s/AKfycby0kaTXoqtulFpAtk_tV90YB3peAhHgMJNk3m796Cm5NvhW--hYfJbEYBRSeM-nfLkD2w/exec';
  var f = document.getElementById('form-rdv');
  if (!f) return;
  var service = f.getAttribute('data-service'), $ = function (id) { return document.getElementById(id); };
  var etat = $('etat'), erreur = $('erreur'), jour = $('jour'), heures = $('heures'), choix = $('choix-heure'), envoi = $('envoyer');
  var pres = $('prestation'), q = new URLSearchParams(location.search), voulu = q.get('debut') || '', jours = [], demande = 0;

  function montrerErreur(t) { erreur.textContent = t; erreur.hidden = !t; }
  function heure(c) { var p = c.slice(11).split(':'); return Number(p[0]) + ' h' + (p[1] === '00' ? '' : ' ' + p[1]); }

  function afficherHeures() {
    var j = jours.filter(function (x) { return x.date === jour.value; })[0];
    heures.textContent = '';
    if (!j) return;
    j.creneaux.forEach(function (c) {
      var l = document.createElement('label'), i = document.createElement('input'), s = document.createElement('span');
      i.type = 'radio'; i.name = 'debut'; i.value = c; i.required = true; i.checked = c === voulu;
      i.setAttribute('aria-label', j.jour + ' à ' + heure(c)); s.textContent = heure(c);
      l.appendChild(i); l.appendChild(s); heures.appendChild(l);
    });
  }

  function charger() {
    var p = pres ? pres.value : 'cession', n = ++demande;
    choix.hidden = true; montrerErreur('');
    if (!p) { etat.textContent = 'Choisissez une prestation pour voir les horaires libres.'; return; }
    etat.textContent = 'Recherche des horaires libres…';
    fetch(API + '?action=creneaux_web&service=' + service + '&prestation=' + encodeURIComponent(p))
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (n !== demande) return;
        if (!d.ok) throw new Error(d.erreur);
        jours = d.jours;
        if (!jours.length) { etat.textContent = 'Aucun horaire libre dans les 10 prochains jours. Appelez-nous au 03 57 75 65 20.'; return; }
        etat.textContent = 'Horaires libres jusqu\u2019au ' + jours[jours.length - 1].jour + '. Durée prévue : ' + d.duree_minutes + ' minutes.';
        jour.textContent = '';
        jours.forEach(function (j) { var o = document.createElement('option'); o.value = j.date; o.textContent = j.jour; jour.appendChild(o); });
        if (jours.some(function (j) { return j.date === voulu.slice(0, 10); })) jour.value = voulu.slice(0, 10);
        choix.hidden = false; afficherHeures();
      })
      .catch(function () {
        if (n !== demande) return;
        etat.textContent = ''; montrerErreur('Les horaires ne s\u2019affichent pas pour le moment. Appelez-nous au 03 57 75 65 20 pour prendre rendez-vous.');
      });
  }

  function valeur(id) { var e = $(id); return !e ? '' : e.type === 'checkbox' ? (e.checked ? 'oui' : 'non') : e.value.trim(); }

  f.addEventListener('submit', function (ev) {
    ev.preventDefault(); montrerErreur('');
    var c = f.querySelector('input[name=debut]:checked');
    if (!c) { montrerErreur('Choisissez un horaire.'); return; }
    var details = [valeur('categorie'), valeur('nombre'), valeur('details')].filter(Boolean).join(' – ');
    var corps = { action: 'reserver_web', service: service, prestation: pres ? pres.value : 'cession', debut: c.value,
      nom: valeur('nom'), telephone: valeur('telephone'), marque: valeur('marque'), electrique: valeur('electrique'),
      compte_sia: valeur('compte_sia'), accord_client: valeur('accord'), details: details, site_web: valeur('site_web') };
    envoi.disabled = true; envoi.textContent = 'Envoi en cours…';
    fetch(API, { method: 'POST', body: JSON.stringify(corps) })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d.ok) {
          $('ok-quand').textContent = d.message; $('ok-apporter').textContent = 'À apporter : ' + d.a_apporter;
          $('ok-sms').hidden = !d.sms_envoye;
          f.hidden = true; $('reussi').hidden = false; $('reussi').focus(); return;
        }
        if (d.code === 'creneau') { voulu = ''; charger(); setTimeout(function () { montrerErreur('Cet horaire vient d\u2019être pris. Choisissez-en un autre.'); }, 0); return; }
        montrerErreur(d.erreur.charAt(0).toUpperCase() + d.erreur.slice(1) + '.');
      })
      .catch(function () { montrerErreur('Nous n\u2019avons pas reçu de confirmation. Appelez-nous au 03 57 75 65 20 pour vérifier votre rendez-vous.'); })
      .then(function () { envoi.disabled = false; envoi.textContent = 'Confirmer le rendez-vous'; });
  });

  if (pres) {
    if (q.get('prestation') && pres.querySelector('option[value="' + CSS.escape(q.get('prestation')) + '"]')) pres.value = q.get('prestation');
    pres.addEventListener('change', function () { voulu = ''; charger(); });
    document.querySelectorAll('[data-choisir]').forEach(function (a) {
      a.addEventListener('click', function () { pres.value = a.getAttribute('data-choisir'); voulu = ''; charger(); });
    });
  }
  if (q.get('marque') && $('marque')) $('marque').value = q.get('marque').slice(0, 60);
  jour.addEventListener('change', function () { voulu = ''; afficherHeures(); });
  charger();
})();
