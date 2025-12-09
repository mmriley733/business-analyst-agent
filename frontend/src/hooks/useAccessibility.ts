/**
 * Accessibility Hooks
 *
 * Hooks for keyboard navigation, focus management,
 * screen reader support, and WCAG compliance.
 */

import { useState, useEffect, useCallback, useRef, RefObject } from 'react';

/**
 * Focus trap for modals and dialogs
 */
export function useFocusTrap<T extends HTMLElement>(
  isActive: boolean = true
): RefObject<T> {
  const containerRef = useRef<T>(null);

  useEffect(() => {
    if (!isActive || !containerRef.current) return;

    const container = containerRef.current;
    const focusableElements = container.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    // Store previously focused element
    const previouslyFocused = document.activeElement as HTMLElement;

    // Focus first element
    firstFocusable?.focus();

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey) {
        // Shift + Tab
        if (document.activeElement === firstFocusable) {
          e.preventDefault();
          lastFocusable?.focus();
        }
      } else {
        // Tab
        if (document.activeElement === lastFocusable) {
          e.preventDefault();
          firstFocusable?.focus();
        }
      }
    };

    container.addEventListener('keydown', handleKeyDown);

    return () => {
      container.removeEventListener('keydown', handleKeyDown);
      // Restore focus
      previouslyFocused?.focus();
    };
  }, [isActive]);

  return containerRef;
}

/**
 * Roving focus for lists and menus
 */
export function useRovingFocus<T extends HTMLElement>(
  items: T[],
  options: {
    orientation?: 'horizontal' | 'vertical' | 'both';
    loop?: boolean;
    onSelect?: (index: number) => void;
  } = {}
) {
  const { orientation = 'vertical', loop = true, onSelect } = options;
  const [focusedIndex, setFocusedIndex] = useState(0);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      const prevKeys = orientation === 'horizontal' ? ['ArrowLeft'] : ['ArrowUp'];
      const nextKeys = orientation === 'horizontal' ? ['ArrowRight'] : ['ArrowDown'];

      if (orientation === 'both') {
        prevKeys.push('ArrowUp', 'ArrowLeft');
        nextKeys.push('ArrowDown', 'ArrowRight');
      }

      if ([...prevKeys, ...nextKeys, 'Home', 'End', 'Enter', ' '].includes(e.key)) {
        e.preventDefault();
      }

      if (prevKeys.includes(e.key)) {
        setFocusedIndex((prev) => {
          if (prev === 0) {
            return loop ? items.length - 1 : 0;
          }
          return prev - 1;
        });
      } else if (nextKeys.includes(e.key)) {
        setFocusedIndex((prev) => {
          if (prev === items.length - 1) {
            return loop ? 0 : items.length - 1;
          }
          return prev + 1;
        });
      } else if (e.key === 'Home') {
        setFocusedIndex(0);
      } else if (e.key === 'End') {
        setFocusedIndex(items.length - 1);
      } else if (e.key === 'Enter' || e.key === ' ') {
        onSelect?.(focusedIndex);
      }
    },
    [items.length, orientation, loop, focusedIndex, onSelect]
  );

  useEffect(() => {
    items[focusedIndex]?.focus();
  }, [focusedIndex, items]);

  return {
    focusedIndex,
    setFocusedIndex,
    handleKeyDown,
  };
}

/**
 * Announce messages to screen readers
 */
export function useAnnounce() {
  const [message, setMessage] = useState('');
  const [politeness, setPoliteness] = useState<'polite' | 'assertive'>('polite');
  const announcerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Create announcer element if it doesn't exist
    let announcer = document.getElementById('sr-announcer');
    if (!announcer) {
      announcer = document.createElement('div');
      announcer.id = 'sr-announcer';
      announcer.setAttribute('aria-live', 'polite');
      announcer.setAttribute('aria-atomic', 'true');
      announcer.style.cssText = `
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
      `;
      document.body.appendChild(announcer);
    }
  }, []);

  const announce = useCallback((text: string, priority: 'polite' | 'assertive' = 'polite') => {
    const announcer = document.getElementById('sr-announcer');
    if (!announcer) return;

    announcer.setAttribute('aria-live', priority);
    // Clear and set message to ensure it's announced
    announcer.textContent = '';
    setTimeout(() => {
      announcer.textContent = text;
    }, 100);

    setMessage(text);
    setPoliteness(priority);
  }, []);

  return { announce, message, politeness };
}

/**
 * Keyboard shortcut handler
 */
interface KeyboardShortcut {
  key: string;
  ctrl?: boolean;
  alt?: boolean;
  shift?: boolean;
  meta?: boolean;
  handler: () => void;
  description?: string;
}

export function useKeyboardShortcuts(shortcuts: KeyboardShortcut[]) {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      for (const shortcut of shortcuts) {
        const keyMatch = e.key.toLowerCase() === shortcut.key.toLowerCase();
        const ctrlMatch = !!shortcut.ctrl === (e.ctrlKey || e.metaKey);
        const altMatch = !!shortcut.alt === e.altKey;
        const shiftMatch = !!shortcut.shift === e.shiftKey;

        if (keyMatch && ctrlMatch && altMatch && shiftMatch) {
          e.preventDefault();
          shortcut.handler();
          return;
        }
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [shortcuts]);

  // Return shortcuts for help display
  return shortcuts.filter((s) => s.description);
}

/**
 * Skip link for keyboard navigation
 */
export function useSkipLink(targetId: string) {
  const skipToContent = useCallback(() => {
    const target = document.getElementById(targetId);
    if (target) {
      target.setAttribute('tabindex', '-1');
      target.focus();
      target.removeAttribute('tabindex');
    }
  }, [targetId]);

  return skipToContent;
}

/**
 * Focus visible detection (keyboard vs mouse focus)
 */
export function useFocusVisible(): boolean {
  const [focusVisible, setFocusVisible] = useState(false);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Tab') {
        setFocusVisible(true);
      }
    };

    const handleMouseDown = () => {
      setFocusVisible(false);
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('mousedown', handleMouseDown);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('mousedown', handleMouseDown);
    };
  }, []);

  return focusVisible;
}

/**
 * Unique ID generator for ARIA relationships
 */
let idCounter = 0;
export function useId(prefix: string = 'id'): string {
  const [id] = useState(() => `${prefix}-${++idCounter}`);
  return id;
}

/**
 * Manage disclosure (expandable content)
 */
export function useDisclosure(defaultOpen: boolean = false) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const id = useId('disclosure');

  const toggle = useCallback(() => setIsOpen((prev) => !prev), []);
  const open = useCallback(() => setIsOpen(true), []);
  const close = useCallback(() => setIsOpen(false), []);

  return {
    isOpen,
    toggle,
    open,
    close,
    buttonProps: {
      'aria-expanded': isOpen,
      'aria-controls': id,
      onClick: toggle,
    },
    contentProps: {
      id,
      hidden: !isOpen,
    },
  };
}

/**
 * Live region for dynamic content updates
 */
export function useLiveRegion(
  initialContent: string = '',
  politeness: 'polite' | 'assertive' = 'polite'
) {
  const [content, setContent] = useState(initialContent);
  const [key, setKey] = useState(0);

  const update = useCallback((newContent: string) => {
    setContent(newContent);
    setKey((prev) => prev + 1);
  }, []);

  const props = {
    'aria-live': politeness,
    'aria-atomic': true,
    key,
  };

  return { content, update, props };
}

/**
 * Error announcement for form validation
 */
export function useFormError() {
  const { announce } = useAnnounce();

  const announceError = useCallback(
    (fieldName: string, error: string) => {
      announce(`Error in ${fieldName}: ${error}`, 'assertive');
    },
    [announce]
  );

  const announceErrors = useCallback(
    (errors: Record<string, string>) => {
      const errorCount = Object.keys(errors).length;
      if (errorCount === 0) return;

      const message =
        errorCount === 1
          ? `Form has 1 error: ${Object.values(errors)[0]}`
          : `Form has ${errorCount} errors. First error: ${Object.values(errors)[0]}`;

      announce(message, 'assertive');
    },
    [announce]
  );

  return { announceError, announceErrors };
}

/**
 * Table navigation for accessible data tables
 */
export function useTableNavigation(
  rows: number,
  cols: number,
  onCellSelect?: (row: number, col: number) => void
) {
  const [currentRow, setCurrentRow] = useState(0);
  const [currentCol, setCurrentCol] = useState(0);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      switch (e.key) {
        case 'ArrowUp':
          e.preventDefault();
          setCurrentRow((prev) => Math.max(0, prev - 1));
          break;
        case 'ArrowDown':
          e.preventDefault();
          setCurrentRow((prev) => Math.min(rows - 1, prev + 1));
          break;
        case 'ArrowLeft':
          e.preventDefault();
          setCurrentCol((prev) => Math.max(0, prev - 1));
          break;
        case 'ArrowRight':
          e.preventDefault();
          setCurrentCol((prev) => Math.min(cols - 1, prev + 1));
          break;
        case 'Home':
          e.preventDefault();
          if (e.ctrlKey) {
            setCurrentRow(0);
          }
          setCurrentCol(0);
          break;
        case 'End':
          e.preventDefault();
          if (e.ctrlKey) {
            setCurrentRow(rows - 1);
          }
          setCurrentCol(cols - 1);
          break;
        case 'Enter':
        case ' ':
          e.preventDefault();
          onCellSelect?.(currentRow, currentCol);
          break;
      }
    },
    [rows, cols, currentRow, currentCol, onCellSelect]
  );

  const getCellProps = useCallback(
    (row: number, col: number) => ({
      tabIndex: row === currentRow && col === currentCol ? 0 : -1,
      'aria-selected': row === currentRow && col === currentCol,
    }),
    [currentRow, currentCol]
  );

  return {
    currentRow,
    currentCol,
    setCurrentRow,
    setCurrentCol,
    handleKeyDown,
    getCellProps,
  };
}

/**
 * Inert management for hiding content from assistive technology
 */
export function useInert(containerRef: RefObject<HTMLElement>, isActive: boolean) {
  useEffect(() => {
    if (!containerRef.current) return;

    const siblings = Array.from(document.body.children).filter(
      (el) => el !== containerRef.current && el.tagName !== 'SCRIPT'
    );

    if (isActive) {
      siblings.forEach((el) => {
        el.setAttribute('inert', '');
        el.setAttribute('aria-hidden', 'true');
      });
    }

    return () => {
      siblings.forEach((el) => {
        el.removeAttribute('inert');
        el.removeAttribute('aria-hidden');
      });
    };
  }, [containerRef, isActive]);
}

export default useFocusTrap;
