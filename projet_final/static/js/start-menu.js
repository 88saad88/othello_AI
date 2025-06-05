document.addEventListener('DOMContentLoaded', function() {
    const playBtn = document.getElementById('play-btn');
    const startMenu = document.getElementById('start-menu');
    const mainGame = document.getElementById('main-game');
    const themeSelect = document.getElementById('theme-select');
    const aiSelect = document.getElementById('ai-select');

    // Vérifier que les éléments existent
    if (!playBtn) {
        console.error('Bouton play-btn non trouvé');
        return;
    }

    if (!themeSelect || !aiSelect) {
        console.error('Éléments de sélection non trouvés');
        return;
    }

    playBtn.addEventListener('click', function() {
        const theme = themeSelect.value;
        const ai = aiSelect.value;

        console.log('Paramètres sélectionnés:', { theme, ai });

        // Construire l'URL avec les paramètres
        const params = new URLSearchParams();
        if (theme) params.append('theme', theme);
        if (ai) params.append('ai', ai);

        // Rediriger vers la route du jeu avec les paramètres
        const url = '/play' + (params.toString() ? '?' + params.toString() : '');
        console.log('Redirection vers:', url);
        
        window.location.href = url;
    });

    // Gestion des changements de thème en temps réel dans le menu
    if (themeSelect) {
        themeSelect.addEventListener('change', function() {
            document.documentElement.setAttribute('data-theme', this.value);
        });
    }
});