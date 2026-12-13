/*
 * Salon de discussion : chat « temps réel » par polling AJAX (jQuery).
 *
 * Toutes les 2 secondes, on demande au serveur les messages plus récents
 * que le dernier affiché (get_messages). Les WebSockets demanderaient des
 * librairies interdites dans ce projet.
 */
$(function () {
  const POLL_DELAY = 2000; // millisecondes entre deux mises à jour

  const $chatBox = $('#chat-box');
  const $form = $('#chat-form');
  const $input = $('#chat-input');
  const $error = $('#chat-error');

  // Adresses données par le template (attributs data-...)
  const messagesUrl = $chatBox.data('messages-url');
  const sendUrl = $chatBox.data('send-url');
  const deleteUrl = $chatBox.data('delete-url');

  const displayedIds = new Set(); // id des messages déjà à l'écran
  let lastId = 0;                 // id du message le plus récent affiché
  let isLoading = false;          // évite deux requêtes en même temps
  let pollTimer = null;

  /** True si l'utilisateur est en bas de la conversation. */
  function isNearBottom() {
    const box = $chatBox[0];
    return box.scrollHeight - box.scrollTop - box.clientHeight < 80;
  }

  /** Fait défiler la conversation jusqu'au dernier message. */
  function scrollToBottom() {
    $chatBox.scrollTop($chatBox[0].scrollHeight);
  }

  /**
   * Construit l'élément HTML d'un message.
   * On utilise .text() et jamais .html() avec le contenu : si quelqu'un
   * écrit "<script>...", ce sera affiché comme du texte et pas exécuté
   * (protection contre les attaques XSS).
   */
  function buildMessage(message) {
    const $message = $('<div>').addClass('chat-message').attr('data-id', message.id);
    if (message.is_mine) {
      $message.addClass('mine');
    }

    const $header = $('<div>').addClass('small text-body-secondary d-flex align-items-center gap-2');
    $('<a>').attr('href', message.author_url).addClass('fw-semibold text-reset')
      .text(message.author).appendTo($header);
    $('<span>').text(message.time).appendTo($header);
    if (message.can_delete) {
      $('<button type="button">').addClass('btn btn-link btn-sm p-0 ms-auto chat-delete')
        .attr('aria-label', 'Supprimer ce message').attr('title', 'Supprimer ce message')
        .data('id', message.id).text('🗑️').appendTo($header);
    }

    $message.append($header);
    $('<div>').addClass('chat-content').text(message.content).appendTo($message);
    return $message;
  }

  /** Ajoute un message à la fin de la conversation (sauf s'il y est déjà). */
  function addMessage(message) {
    if (displayedIds.has(message.id)) {
      return;
    }
    displayedIds.add(message.id);
    lastId = Math.max(lastId, message.id);
    $('#chat-empty').remove();
    $chatBox.append(buildMessage(message));
  }

  /** Retire de l'écran les messages supprimés par la modération. */
  function removeDeletedMessages(existingIds) {
    const stillThere = new Set(existingIds);
    $chatBox.find('.chat-message').each(function () {
      const id = Number($(this).attr('data-id'));
      if (!stillThere.has(id)) {
        $(this).remove();
        displayedIds.delete(id);
      }
    });
  }

  /** Affiche « Aucun message » quand le salon est vide. */
  function showEmptyMessage() {
    if (displayedIds.size === 0 && $('#chat-empty').length === 0) {
      $chatBox.append($('<p id="chat-empty" class="text-body-secondary text-center my-auto">')
        .text('Aucun message. Lancez la conversation !'));
    }
  }

  /** Demande au serveur les nouveaux messages et les affiche. */
  function fetchNewMessages() {
    if (isLoading) {
      return;
    }
    isLoading = true;
    const wasNearBottom = isNearBottom();
    const firstId = displayedIds.size > 0 ? Math.min(...displayedIds) : 0;

    $.getJSON(messagesUrl, { after: lastId, first: firstId })
      .done(function (data) {
        $('#chat-empty').remove();
        data.messages.forEach(addMessage);
        if (data.ids) {
          removeDeletedMessages(data.ids);
        }
        showEmptyMessage();
        // On ne fait défiler que si l'utilisateur était déjà en bas : on ne
        // l'interrompt pas s'il relit d'anciens messages.
        if (data.messages.length > 0 && wasNearBottom) {
          scrollToBottom();
        }
      })
      .fail(function (xhr) {
        if (xhr.status === 403 || xhr.status === 404) {
          // Retiré de l'orchestre ou orchestre supprimé : on arrête.
          clearInterval(pollTimer);
          $error.text('Vous n\'avez plus accès à ce salon.');
          $form.find('input, button').prop('disabled', true);
        }
      })
      .always(function () {
        isLoading = false;
      });
  }

  // ----- Envoi d'un message (bouton Envoyer ou touche Entrée) -----
  $form.on('submit', function (event) {
    event.preventDefault(); // pas de rechargement de la page
    const content = $input.val().trim();
    if (content === '') {
      return;
    }
    $.post(sendUrl, { content: content })
      .done(function (data) {
        $input.val('');
        $error.text('');
        addMessage(data.message);
        scrollToBottom();
      })
      .fail(function (xhr) {
        const response = xhr.responseJSON;
        $error.text(response && response.error ? response.error : 'Envoi impossible.');
      });
  });

  // ----- Émojis : insertion à l'endroit du curseur -----
  $('.emoji-btn').on('click', function () {
    const emoji = String($(this).data('emoji'));
    const input = $input[0];
    const start = input.selectionStart;
    const end = input.selectionEnd;
    input.value = input.value.slice(0, start) + emoji + input.value.slice(end);
    input.focus();
    input.setSelectionRange(start + emoji.length, start + emoji.length);
  });

  // ----- Modération : suppression d'un message par l'administrateur -----
  // .on('click', '.chat-delete', ...) : fonctionne aussi pour les boutons
  // ajoutés plus tard dans la page (délégation d'événement).
  $chatBox.on('click', '.chat-delete', function () {
    const id = $(this).data('id');
    if (!confirm('Supprimer ce message pour tous les membres ?')) {
      return;
    }
    $.post(deleteUrl, { message_id: id }).done(function () {
      $chatBox.find('.chat-message[data-id="' + id + '"]').remove();
      displayedIds.delete(id);
      showEmptyMessage();
    });
  });

  // ----- Démarrage -----
  fetchNewMessages(); // charge l'historique à l'ouverture
  pollTimer = setInterval(function () {
    // Onglet caché : inutile d'interroger le serveur
    if (!document.hidden) {
      fetchNewMessages();
    }
  }, POLL_DELAY);
  $input.trigger('focus');
});
