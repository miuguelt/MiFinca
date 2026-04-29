# Guía de Mejoras UI/UX

## Resumen

Implementación de mejoras de interfaz y experiencia de usuario:
- Dark Mode con múltiples temas
- Animaciones de transición entre páginas
- Accesibilidad mejorada (ARIA, keyboard navigation)
- Skip links para navegación rápida

---

## Componentes Implementados

### 1. ThemeToggle - Cambio de Tema

**Archivo**: `src/shared/ui/theme-toggle/ThemeToggle.tsx`

Permite cambiar entre temas claro/oscuro y otros temas disponibles.

**Uso**:
```tsx
import { ThemeToggle } from '@/features/ui-ux';

// Toggle simple (solo light/dark)
<ThemeToggle />

// Dropdown con todos los temas
<ThemeToggle variant="dropdown" allThemes />

// Con label visible
<ThemeToggle showLabel />

// Botones individuales
<ThemeToggle variant="buttons" />
```

**Temas disponibles**:
- `light` - Modo claro
- `dark` - Modo oscuro
- `nature` - Verde naturaleza
- `ocean` - Azul océano
- `forest` - Verde bosque

---

### 2. PageTransition - Animaciones de Página

**Archivo**: `src/shared/ui/transitions/PageTransition.tsx`

Envuelve páginas con animaciones suaves.

**Uso**:
```tsx
import { PageTransition, StaggerContainer, StaggerItem, FadeIn } from '@/features/ui-ux';

// Transición de página completa
<PageTransition variant="fade">
  <MiPagina />
</PageTransition>

// Variantes: 'fade' | 'slide' | 'scale' | 'slideUp'
<PageTransition variant="slide" duration={0.4}>
  <MiPagina />
</PageTransition>

// Animación escalonada de elementos
<StaggerContainer staggerDelay={0.1}>
  <StaggerItem><Card /></StaggerItem>
  <StaggerItem><Card /></StaggerItem>
  <StaggerItem><Card /></StaggerItem>
</StaggerContainer>

// Fade in simple
<FadeIn delay={0.2} direction="up">
  <Contenido />
</FadeIn>
```

**Características**:
- Respeta `prefers-reduced-motion`
- Transiciones suaves con easing
- Soporte para AnimatePresence

---

### 3. SkipLink - Enlaces de Accesibilidad

**Archivo**: `src/shared/ui/accessibility/SkipLink.tsx`

Permite saltar directamente a secciones principales.

**Uso**:
```tsx
import { SkipLink, SkipLinks } from '@/features/ui-ux';

// Enlace único
<SkipLink targetId="main-content" />
<main id="main-content" tabIndex={-1}>
  ...
</main>

// Múltiples enlaces
<SkipLinks
  links={[
    { targetId: 'main-content', label: 'Saltar al contenido' },
    { targetId: 'navigation', label: 'Saltar a navegación' },
    { targetId: 'search', label: 'Saltar a búsqueda' },
  ]}
/>
```

**Comportamiento**:
- Invisible por defecto
- Aparece al presionar Tab
- Oculta al hacer click o perder foco
- Enfoca y hace scroll al destino

---

### 4. useFocusTrap - Atrapar Foco

**Archivo**: `src/shared/hooks/useFocusTrap.ts`

Mantiene el foco dentro de modales/dropdowns.

**Uso**:
```tsx
import { useFocusTrap, useAutoFocus } from '@/features/ui-ux';

// En un modal
function Modal({ isOpen, onClose }) {
  const ref = useFocusTrap<HTMLDivElement>({
    isActive: isOpen,
    onEscape: onClose,
  });

  return (
    <div ref={ref} role="dialog" aria-modal="true">
      ...
    </div>
  );
}

// Auto-focus en input
function Form() {
  const inputRef = useAutoFocus<HTMLInputElement>();

  return <input ref={inputRef} />;
}

// Navegación por teclado en listas
function List({ items }) {
  const { containerRef, highlightedIndex, handleKeyDown } =
    useKeyboardNavigation(items.length, {
      onSelect: (index) => console.log('Selected:', index),
      onEscape: () => console.log('Escaped'),
    });

  return (
    <ul ref={containerRef} onKeyDown={handleKeyDown}>
      {items.map((item, i) => (
        <li
          key={i}
          className={i === highlightedIndex ? 'highlighted' : ''}
        >
          {item}
        </li>
      ))}
    </ul>
  );
}
```

---

## Uso del ThemeProvider

El ThemeProvider ya está implementado en `src/app/providers/ThemeContext.tsx`:

```tsx
import { ThemeProvider, useTheme } from '@/app/providers/ThemeContext';

// En App.tsx
<ThemeProvider defaultTheme="nature">
  <App />
</ThemeProvider>

// En cualquier componente
const { theme, setTheme, colors } = useTheme();

// Cambiar tema
setTheme('dark');
```

**Características**:
- Persistencia en sessionStorage
- Detección de prefers-color-scheme
- CSS variables dinámicas
- Clase `.dark` en html para Tailwind

---

## Mejoras de Accesibilidad

### ARIA Labels

Agregar a componentes existentes:

```tsx
// Botones
<button aria-label="Cerrar menú">×</button>

// Inputs
<input aria-describedby="email-error" aria-invalid={hasError} />
<span id="email-error" role="alert">{error}</span>

// Navegación
<nav aria-label="Principal">
  <ul role="menubar">
    <li role="none"><a role="menuitem" href="/">Inicio</a></li>
  </ul>
</nav>

// Live regions
<div aria-live="polite" aria-atomic="true">
  {notification}
</div>

<div aria-live="assertive">
  {errorMessage}
</div>
```

### Keyboard Navigation

```tsx
// Tabindex estratégico
<div tabIndex={0}>Focalizable</div>
<div tabIndex={-1}>Programáticamente focalizable</div>

// Focus visible
:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

// Skip links
<a href="#main" className="sr-only focus:not-sr-only">
  Saltar al contenido
</a>
```

### Screen Readers

```tsx
// Texto solo para screen readers
<span className="sr-only">Abrir menú</span>

// Ocultar visualmente pero mantener para SR
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border-width: 0;
}

// Anunciar cambios
const announce = (message: string) => {
  const announcer = document.getElementById('announcer');
  if (announcer) {
    announcer.textContent = message;
  }
};
```

---

## Testing de Accesibilidad

### Lighthouse

```bash
# Audit de accesibilidad
npx lighthouse http://localhost:5173 --only-categories=accessibility
```

### Axe DevTools

Instalar extensión de Chrome/Firefox para detectar problemas.

### Testing Manual

1. **Navegación por teclado**: Tab, Shift+Tab, Enter, Escape
2. **Screen reader**: NVDA, JAWS, VoiceOver
3. **Zoom**: 200%, 400%
4. **Contraste**: Deque Color Contrast Analyzer

---

## Mejores Prácticas

### 1. prefers-reduced-motion

```tsx
import { useReducedMotion } from 'framer-motion';

const shouldReduceMotion = useReducedMotion();

// Desactivar animaciones si es necesario
{!shouldReduceMotion && <AnimatedComponent />}
```

### 2. Focus Management

```tsx
// Restaurar foco después de acciones
const previousFocus = document.activeElement;
// ... hacer algo ...
(previousFocus as HTMLElement)?.focus();
```

### 3. Color Contrast

- Texto normal: ratio 4.5:1 mínimo
- Texto grande: ratio 3:1 mínimo
- Componentes UI: ratio 3:1 mínimo

### 4. Semántica HTML

```tsx
// ✅ Bien
<header>
  <nav aria-label="Principal">
    <ul>
      <li><a href="/">Inicio</a></li>
    </ul>
  </nav>
</header>
<main id="main-content">
  <h1>Título</h1>
  <section aria-labelledby="section-title">
    <h2 id="section-title">Subtítulo</h2>
  </section>
</main>
<footer>...</footer>

// ❌ Evitar
<div className="header">
  <div className="nav">
    <div className="link">Inicio</div>
  </div>
</div>
```

---

## Recursos

- [WCAG 2.1](https://www.w3.org/WAI/WCAG21/quickref/)
- [WAI-ARIA](https://www.w3.org/WAI/ARIA/)
- [Inclusive Components](https://inclusive-components.design/)
- [A11y Project](https://www.a11yproject.com/)
