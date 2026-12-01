#!/bin/bash
# Script de mirror automático bidireccional entre GitHub y GitLab.
# Ejecuta 'push' a ambos remotos 'origin' (GitHub) y 'gitlab' (GitLab).
# Útil para mantener sincronizados los repositorios tras commits locales.

set -e

# Obtener el nombre de la rama actual
BRANCH=$(git rev-parse --abbrev-ref HEAD)

echo "Mirando rama $BRANCH a origin (GitHub) y gitlab (GitLab)..."

# Push a GitHub (origin)
echo "→ Push a GitHub (origin)..."
git push origin "$BRANCH"

# Push a GitLab (gitlab)
echo "→ Push a GitLab (gitlab)..."
git push gitlab "$BRANCH"

echo "Mirror completado."
