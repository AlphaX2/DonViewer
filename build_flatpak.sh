flatpak-builder --force-clean --install-deps-from=flathub --repo=repo build-dir manifest.yml
flatpak build-bundle repo io.github.alphax2.donviewer.flatpak io.github.alphax2.donviewer --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo
