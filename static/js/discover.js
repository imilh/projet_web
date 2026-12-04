/*
 * Page « Découvrir » : met à jour la liste des orchestres pendant qu'on
 * change les filtres, sans recharger toute la page (AJAX avec jQuery).
 *
 * Le filtrage reste fait par le SERVEUR (vue discover dans views.py) :
 * jQuery envoie seulement les filtres et affiche la réponse.
 */
$(function () {
  const $form = $('#filter-form');
  const $list = $('#orchestra-list');
  let typingTimer = null;

  /** Demande au serveur la liste filtrée et la met dans la page. */
  function reloadList() {
    // serialize() transforme le formulaire en "city=Mulhouse&style=jazz..."
    const query = $form.serialize();
    $.get($form.attr('action'), query, function (html) {
      $list.html(html);
      // Met à jour l'adresse : la recherche reste dans l'historique et
      // peut être partagée ou rechargée avec F5.
      history.replaceState(null, '', '?' + query);
    });
  }

  // Bouton « Filtrer » ou touche Entrée : pas de rechargement de la page
  $form.on('submit', function (event) {
    event.preventDefault();
    reloadList();
  });

  // Listes déroulantes : mise à jour dès qu'on change la valeur
  $form.find('select').on('change', reloadList);

  // Champs texte : on attend 300 ms sans frappe avant d'interroger le
  // serveur, pour ne pas envoyer une requête à chaque lettre.
  $form.find('input[type="text"]').on('input', function () {
    clearTimeout(typingTimer);
    typingTimer = setTimeout(reloadList, 300);
  });
});
