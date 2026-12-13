from django import forms

from accounts.forms import add_bootstrap_classes, city_widget
from .models import Orchestra


def normalize_instruments(text):
    """Nettoie une liste d'instruments tapée par l'utilisateur.

    " Violon,flûte , ,violon" devient "violon, flûte" : minuscules, espaces
    retirés, vides et doublons supprimés. Les filtres de recherche marchent
    ainsi mieux.
    """
    instruments = []
    for name in text.split(','):
        name = name.strip().lower()
        if name and name not in instruments:
            instruments.append(name)
    return ', '.join(instruments)


class OrchestraForm(forms.ModelForm):
    class Meta:
        model = Orchestra
        # creator et created_at ne sont pas dans le formulaire : la vue les
        # remplit elle-même (on ne fait pas confiance au navigateur pour ça).
        fields = ['name', 'city', 'musical_style', 'description',
                  'wanted_instruments', 'recruitment_open']
        help_texts = {
            'wanted_instruments': 'Séparés par des virgules, ex. « violon, flûte, contrebasse ».',
        }
        widgets = {
            'city': city_widget(),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        """Ajoute les classes Bootstrap aux champs."""
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_wanted_instruments(self):
        """Nettoie la liste des instruments recherchés."""
        return normalize_instruments(self.cleaned_data['wanted_instruments'])
