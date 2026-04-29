import os
import re

file_path = r'c:\Users\Miguel\Documents\Aplicaciones\4VillaLuz\VillaLuzFront\src\widgets\dashboard\sidebarConfig.tsx'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace ['Administrador', 'Instructor', 'Aprendiz'] with all 7 roles
content = content.replace("['Administrador', 'Instructor', 'Aprendiz']", "['Administrador', 'Propietario', 'Capataz', 'Instructor', 'Veterinario', 'Aprendiz', 'Operario']")

# Update Administration section to include Propietario and Capataz
content = content.replace("roles: ['Administrador']", "roles: ['Administrador', 'Propietario', 'Capataz']")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("sidebarConfig.tsx updated successfully.")
