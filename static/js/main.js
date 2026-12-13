/*
 * Code JavaScript (jQuery) commun à toutes les pages.
 * Chargé par base.html après jQuery et Bootstrap.
 */

/*
 * Jeton CSRF pour les requêtes AJAX.
 * Django refuse (erreur 403) tout POST sans jeton CSRF. Dans un formulaire
 * HTML, {% csrf_token %} l'ajoute ; pour les $.post de jQuery, on lit le
 * jeton dans la balise <meta name="csrf-token"> de base.html et on l'envoie
 * dans l'en-tête X-CSRFToken.
 * On ne l'envoie qu'à NOTRE serveur (!settings.crossDomain) et pas pour les
 * simples lectures (GET) : un autre site n'a pas à connaître ce jeton.
 */
const csrfToken = $('meta[name="csrf-token"]').attr('content');

$.ajaxSetup({
  beforeSend: function (xhr, settings) {
    const isReadOnly = /^(GET|HEAD|OPTIONS)$/.test(settings.type);
    if (!isReadOnly && !settings.crossDomain) {
      xhr.setRequestHeader('X-CSRFToken', csrfToken);
    }
  },
});

/**
 * Met à jour le texte du bouton de thème selon le thème actuel.
 * @param {string} theme "light" ou "dark"
 */
function updateThemeButton(theme) {
  const label = theme === 'dark' ? '☀️ Thème clair' : '🌙 Thème sombre';
  $('#theme-toggle').text(label);
}

/**
 * Autocomplétion des villes avec l'API publique geo.api.gouv.fr (API du
 * gouvernement, gratuite et sans clé). Exemple de réponse pour
 * ?nom=mulh : [{"nom": "Mulhouse", "codeDepartement": "68"}, ...]
 * Les suggestions sont placées dans une balise <datalist> reliée au champ :
 * le navigateur les affiche sous le champ, sans librairie supplémentaire.
 */
const CITY_API_URL = 'https://geo.api.gouv.fr/communes';

/** Branche l'autocomplétion sur un champ ville (index sert à nommer sa datalist). */
function setupCityAutocomplete(index, input) {
  const $input = $(input);
  const listId = 'city-suggestions-' + index;
  const $list = $('<datalist>').attr('id', listId).insertAfter($input);
  $input.attr('list', listId);

  let timer = null;
  $input.on('input', function () {
    // On attend 300 ms sans frappe avant d'interroger l'API : pas une
    // requête par lettre tapée.
    clearTimeout(timer);
    const name = $input.val().trim();
    if (name.length < 2) {
      $list.empty();
      return;
    }
    timer = setTimeout(function () {
      $.getJSON(CITY_API_URL, {
        nom: name,
        fields: 'nom,codeDepartement',
        boost: 'population', // les grandes villes d'abord
        limit: 6,
      }).done(function (communes) {
        $list.empty();
        communes.forEach(function (commune) {
          // .attr / .text : le texte reçu n'est jamais interprété comme du HTML
          $('<option>').attr('value', commune.nom).text(commune.codeDepartement)
            .appendTo($list);
        });
      });
      // Pas de .fail() : si l'API ne répond pas, le champ reste un champ
      // texte normal et l'utilisateur tape sa ville lui-même.
    }, 300);
  });
}

// Gestionnaires d'événements, branchés une fois la page chargée.
$(function () {
  const $html = $('html');
  updateThemeButton($html.attr('data-bs-theme'));

  // ----- Thème clair / sombre -----
  // Clic sur le bouton : on inverse l'attribut data-bs-theme de <html>,
  // Bootstrap et style.css changent alors toutes les couleurs. Si
  // l'utilisateur est connecté, on enregistre aussi son choix en base.
  $('#theme-toggle').on('click', function () {
    const newTheme = $html.attr('data-bs-theme') === 'dark' ? 'light' : 'dark';
    $html.attr('data-bs-theme', newTheme);
    updateThemeButton(newTheme);

    const saveUrl = $(this).data('save-url'); // absent si visiteur anonyme
    if (saveUrl) {
      $.post(saveUrl, { theme: newTheme });
    }
  });

  // ----- Favoris -----
  // $(document).on('submit', '.favorite-form', ...) : un seul gestionnaire
  // pour tous les boutons favoris du site (page de détail et page des favoris).
  $(document).on('submit', '.favorite-form', function (event) {
    event.preventDefault(); // pas de rechargement : on envoie en AJAX
    const $form = $(this);
    const $button = $form.find('button');
    $button.prop('disabled', true);

    $.post($form.attr('action'))
      .done(function (data) {
        if ($form.data('remove-on-success')) {
          // Page des favoris : la carte disparaît
          $form.closest('.favorite-item').fadeOut(200, function () {
            $(this).remove();
            if ($('.favorite-item').length === 0) {
              $('#favorites-empty').removeClass('d-none');
            }
          });
        } else {
          // Page de détail : le bouton change d'état
          $button.attr('aria-pressed', data.is_favorite ? 'true' : 'false')
            .text(data.is_favorite ? '★ Dans mes favoris' : '☆ Ajouter aux favoris');
        }
      })
      .fail(function () {
        alert('Impossible de modifier vos favoris. Réessayez.');
      })
      .always(function () {
        $button.prop('disabled', false);
      });
  });

  // ----- Autocomplétion des villes -----
  $('[data-city-autocomplete]').each(setupCityAutocomplete);
});
