/**
 * Responsive Design Hooks
 *
 * Hooks for mobile-first responsive design, breakpoint detection,
 * and device capability detection.
 */

import { useState, useEffect, useCallback, useMemo } from 'react';

// Tailwind CSS default breakpoints
export const breakpoints = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
} as const;

export type Breakpoint = keyof typeof breakpoints;

interface WindowSize {
  width: number;
  height: number;
}

interface DeviceInfo {
  isMobile: boolean;
  isTablet: boolean;
  isDesktop: boolean;
  isTouch: boolean;
  isLandscape: boolean;
  isPortrait: boolean;
  devicePixelRatio: number;
}

interface BreakpointState {
  current: Breakpoint | 'xs';
  isXs: boolean;
  isSm: boolean;
  isMd: boolean;
  isLg: boolean;
  isXl: boolean;
  is2xl: boolean;
  isSmUp: boolean;
  isMdUp: boolean;
  isLgUp: boolean;
  isXlUp: boolean;
  is2xlUp: boolean;
  isSmDown: boolean;
  isMdDown: boolean;
  isLgDown: boolean;
  isXlDown: boolean;
}

/**
 * Hook for window size
 */
export function useWindowSize(): WindowSize {
  const [windowSize, setWindowSize] = useState<WindowSize>({
    width: typeof window !== 'undefined' ? window.innerWidth : 0,
    height: typeof window !== 'undefined' ? window.innerHeight : 0,
  });

  useEffect(() => {
    let timeoutId: ReturnType<typeof setTimeout>;

    const handleResize = () => {
      // Debounce resize events
      clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        setWindowSize({
          width: window.innerWidth,
          height: window.innerHeight,
        });
      }, 100);
    };

    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('resize', handleResize);
      clearTimeout(timeoutId);
    };
  }, []);

  return windowSize;
}

/**
 * Hook for current breakpoint
 */
export function useBreakpoint(): BreakpointState {
  const { width } = useWindowSize();

  return useMemo(() => {
    const current: Breakpoint | 'xs' =
      width >= breakpoints['2xl']
        ? '2xl'
        : width >= breakpoints.xl
        ? 'xl'
        : width >= breakpoints.lg
        ? 'lg'
        : width >= breakpoints.md
        ? 'md'
        : width >= breakpoints.sm
        ? 'sm'
        : 'xs';

    return {
      current,
      isXs: current === 'xs',
      isSm: current === 'sm',
      isMd: current === 'md',
      isLg: current === 'lg',
      isXl: current === 'xl',
      is2xl: current === '2xl',
      isSmUp: width >= breakpoints.sm,
      isMdUp: width >= breakpoints.md,
      isLgUp: width >= breakpoints.lg,
      isXlUp: width >= breakpoints.xl,
      is2xlUp: width >= breakpoints['2xl'],
      isSmDown: width < breakpoints.md,
      isMdDown: width < breakpoints.lg,
      isLgDown: width < breakpoints.xl,
      isXlDown: width < breakpoints['2xl'],
    };
  }, [width]);
}

/**
 * Hook for matching a specific media query
 */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia(query);
    setMatches(mediaQuery.matches);

    const handleChange = (e: MediaQueryListEvent) => {
      setMatches(e.matches);
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, [query]);

  return matches;
}

/**
 * Hook for device information
 */
export function useDevice(): DeviceInfo {
  const { width, height } = useWindowSize();
  const isTouch = useMediaQuery('(pointer: coarse)');

  return useMemo(() => {
    const isMobile = width < breakpoints.md;
    const isTablet = width >= breakpoints.md && width < breakpoints.lg;
    const isDesktop = width >= breakpoints.lg;
    const isLandscape = width > height;
    const isPortrait = height > width;

    return {
      isMobile,
      isTablet,
      isDesktop,
      isTouch,
      isLandscape,
      isPortrait,
      devicePixelRatio: typeof window !== 'undefined' ? window.devicePixelRatio : 1,
    };
  }, [width, height, isTouch]);
}

/**
 * Hook for mobile-specific behaviors
 */
export function useMobile() {
  const { isMobile, isTouch } = useDevice();
  const [isKeyboardOpen, setIsKeyboardOpen] = useState(false);

  useEffect(() => {
    if (!isMobile) return;

    const initialHeight = window.innerHeight;

    const handleResize = () => {
      // On mobile, keyboard opening reduces viewport height
      const currentHeight = window.innerHeight;
      setIsKeyboardOpen(currentHeight < initialHeight * 0.75);
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [isMobile]);

  return {
    isMobile,
    isTouch,
    isKeyboardOpen,
  };
}

/**
 * Hook for scroll lock (useful for modals on mobile)
 */
export function useScrollLock(locked: boolean): void {
  useEffect(() => {
    if (!locked) return;

    const originalStyle = window.getComputedStyle(document.body).overflow;
    const originalPaddingRight = window.getComputedStyle(document.body).paddingRight;

    // Calculate scrollbar width
    const scrollbarWidth = window.innerWidth - document.documentElement.clientWidth;

    document.body.style.overflow = 'hidden';
    document.body.style.paddingRight = `${scrollbarWidth}px`;

    return () => {
      document.body.style.overflow = originalStyle;
      document.body.style.paddingRight = originalPaddingRight;
    };
  }, [locked]);
}

/**
 * Hook for safe area insets (notch, home indicator)
 */
export function useSafeArea() {
  const [safeArea, setSafeArea] = useState({
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
  });

  useEffect(() => {
    const updateSafeArea = () => {
      const style = getComputedStyle(document.documentElement);
      setSafeArea({
        top: parseInt(style.getPropertyValue('--sat') || '0', 10),
        right: parseInt(style.getPropertyValue('--sar') || '0', 10),
        bottom: parseInt(style.getPropertyValue('--sab') || '0', 10),
        left: parseInt(style.getPropertyValue('--sal') || '0', 10),
      });
    };

    // Set CSS variables for safe area
    document.documentElement.style.setProperty('--sat', 'env(safe-area-inset-top)');
    document.documentElement.style.setProperty('--sar', 'env(safe-area-inset-right)');
    document.documentElement.style.setProperty('--sab', 'env(safe-area-inset-bottom)');
    document.documentElement.style.setProperty('--sal', 'env(safe-area-inset-left)');

    updateSafeArea();

    window.addEventListener('resize', updateSafeArea);
    return () => window.removeEventListener('resize', updateSafeArea);
  }, []);

  return safeArea;
}

/**
 * Hook for viewport height (fixes 100vh on mobile)
 */
export function useViewportHeight(): number {
  const [vh, setVh] = useState(typeof window !== 'undefined' ? window.innerHeight : 0);

  useEffect(() => {
    const updateVh = () => {
      setVh(window.innerHeight);
      // Set CSS variable for use in styles
      document.documentElement.style.setProperty('--vh', `${window.innerHeight * 0.01}px`);
    };

    updateVh();

    window.addEventListener('resize', updateVh);
    window.addEventListener('orientationchange', updateVh);

    return () => {
      window.removeEventListener('resize', updateVh);
      window.removeEventListener('orientationchange', updateVh);
    };
  }, []);

  return vh;
}

/**
 * Hook for responsive value selection
 */
export function useResponsiveValue<T>(values: {
  xs?: T;
  sm?: T;
  md?: T;
  lg?: T;
  xl?: T;
  '2xl'?: T;
  default: T;
}): T {
  const { current } = useBreakpoint();

  return useMemo(() => {
    const breakpointOrder: (Breakpoint | 'xs')[] = ['xs', 'sm', 'md', 'lg', 'xl', '2xl'];
    const currentIndex = breakpointOrder.indexOf(current);

    // Find the closest defined value at or below current breakpoint
    for (let i = currentIndex; i >= 0; i--) {
      const bp = breakpointOrder[i];
      if (values[bp] !== undefined) {
        return values[bp] as T;
      }
    }

    return values.default;
  }, [current, values]);
}

/**
 * Hook for detecting network status
 */
export function useOnlineStatus(): boolean {
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  return isOnline;
}

/**
 * Hook for detecting connection quality
 */
export function useConnectionQuality() {
  const [quality, setQuality] = useState<{
    effectiveType: string;
    downlink: number;
    rtt: number;
    saveData: boolean;
  }>({
    effectiveType: '4g',
    downlink: 10,
    rtt: 50,
    saveData: false,
  });

  useEffect(() => {
    const connection = (navigator as any).connection;
    if (!connection) return;

    const updateQuality = () => {
      setQuality({
        effectiveType: connection.effectiveType || '4g',
        downlink: connection.downlink || 10,
        rtt: connection.rtt || 50,
        saveData: connection.saveData || false,
      });
    };

    updateQuality();
    connection.addEventListener('change', updateQuality);
    return () => connection.removeEventListener('change', updateQuality);
  }, []);

  return quality;
}

export default useBreakpoint;
