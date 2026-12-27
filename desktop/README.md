# Toolify pour Windows x64

Cette préversion non signée charge [le site Toolify](https://toolify.elion7721.workers.dev/) dans Microsoft Edge WebView2. Elle requiert Windows 10 ou 11 x64, une connexion Internet et le [runtime WebView2 Evergreen](https://developer.microsoft.com/microsoft-edge/webview2/). Le runtime .NET est inclus. L’icône reprend le PNG du site.

Lancez `Toolify.exe` depuis un dossier personnel. La barre propose le retour, l’accueil, l’actualisation, l’ouverture du site dans le navigateur et les licences. L’application utilise son propre profil sous `%LOCALAPPDATA%\Toolify\WebView2`. Les cookies, favoris locaux et réglages du navigateur habituel ne sont pas repris. Pour effacer le profil local, sauvegardez vos données, quittez Toolify et supprimez uniquement ce dossier.

La vue accepte la navigation sur l’origine HTTPS de Toolify. Les autres liens HTTPS demandent confirmation et s’ouvrent dans le navigateur. Les fenêtres automatiques et protocoles externes sont bloqués. Les exports du site et de ses URL blob demandent où enregistrer le fichier. Les outils nécessitant une fenêtre distincte, un protocole externe ou une authentification tierce peuvent nécessiter le navigateur.

## Compiler et vérifier

Dans ce dossier, avec le SDK .NET indiqué dans global.json, exécutez ces commandes sous PowerShell.

```powershell
dotnet restore Toolify.csproj --locked-mode -warnaserror
dotnet run --project tests/Checks.csproj -c Release
dotnet publish Toolify.csproj -c Release -o out --no-restore -warnaserror
$p = Start-Process -FilePath "$PWD/out/Toolify.exe" -ArgumentList '--smoke' -PassThru -Wait
if ($p.ExitCode -ne 0) { throw "Échec WebView2" }
Get-FileHash out/Toolify.exe -Algorithm SHA256
```

Le test Windows charge un document local de contrôle intercepté dans un profil temporaire, puis vérifie le blocage d’une autre origine. Il ne valide ni une connexion utilisateur, ni les services IA, ni les paiements. Pour vérifier manuellement, lancez la version normale, cherchez un calcul local, exportez un résultat et vérifiez la reprise après une coupure réseau.

Le workflow Windows vérifie le client et ne conserve le fichier accompagné de son empreinte que si les tests réussissent sur un envoi de branche prévu ou une exécution manuelle. Aucune publication de version, modification du site ou opération Cloudflare. Pour revenir en arrière, quittez cette version et réutilisez le navigateur.
