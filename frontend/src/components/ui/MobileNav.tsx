/**
 * Mobile Navigation Component
 *
 * Bottom navigation and mobile-optimized navigation patterns.
 */

import React, { useState, useEffect } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useMobile, useScrollLock, useSafeArea, useFocusTrap } from '../../hooks';

interface NavItem {
  path: string;
  label: string;
  icon: React.ReactNode;
  badge?: number;
}

interface MobileNavProps {
  items: NavItem[];
  className?: string;
}

// Bottom Tab Navigation
export const BottomNav: React.FC<MobileNavProps> = ({ items, className = '' }) => {
  const safeArea = useSafeArea();
  const location = useLocation();

  return (
    <nav
      className={`
        fixed bottom-0 left-0 right-0 z-50
        bg-white dark:bg-gray-900 border-t border-gray-200 dark:border-gray-700
        md:hidden
        ${className}
      `}
      style={{ paddingBottom: safeArea.bottom }}
      role="navigation"
      aria-label="Mobile navigation"
    >
      <div className="flex items-center justify-around h-16">
        {items.slice(0, 5).map((item) => {
          const isActive = location.pathname === item.path;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={`
                flex flex-col items-center justify-center flex-1 h-full
                text-xs font-medium transition-colors duration-200
                ${
                  isActive
                    ? 'text-primary-600 dark:text-primary-400'
                    : 'text-gray-500 dark:text-gray-400'
                }
              `}
              aria-current={isActive ? 'page' : undefined}
            >
              <div className="relative">
                <span className="w-6 h-6">{item.icon}</span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span
                    className="
                      absolute -top-1 -right-1 flex items-center justify-center
                      min-w-[16px] h-4 px-1 text-[10px] font-bold
                      bg-danger-500 text-white rounded-full
                    "
                  >
                    {item.badge > 99 ? '99+' : item.badge}
                  </span>
                )}
              </div>
              <span className="mt-1">{item.label}</span>
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
};

// Slide-out Mobile Menu
interface MobileMenuProps {
  isOpen: boolean;
  onClose: () => void;
  children: React.ReactNode;
}

export const MobileMenu: React.FC<MobileMenuProps> = ({ isOpen, onClose, children }) => {
  const menuRef = useFocusTrap<HTMLDivElement>(isOpen);
  useScrollLock(isOpen);

  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 md:hidden">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/50 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Menu panel */}
      <div
        ref={menuRef}
        className={`
          absolute inset-y-0 left-0 w-72 max-w-[80vw]
          bg-white dark:bg-gray-900 shadow-xl
          transform transition-transform duration-300 ease-out
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
        `}
        role="dialog"
        aria-modal="true"
        aria-label="Mobile menu"
      >
        <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
          <span className="text-lg font-semibold text-gray-900 dark:text-white">Menu</span>
          <button
            type="button"
            onClick={onClose}
            className="p-2 -mr-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            aria-label="Close menu"
          >
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div className="overflow-y-auto h-full pb-20">{children}</div>
      </div>
    </div>
  );
};

// Hamburger Menu Button
interface HamburgerButtonProps {
  isOpen: boolean;
  onClick: () => void;
  className?: string;
}

export const HamburgerButton: React.FC<HamburgerButtonProps> = ({
  isOpen,
  onClick,
  className = '',
}) => {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`
        inline-flex items-center justify-center p-2 rounded-lg
        text-gray-500 dark:text-gray-400
        hover:bg-gray-100 dark:hover:bg-gray-800
        focus:outline-none focus:ring-2 focus:ring-primary-500
        transition-colors duration-200
        md:hidden
        ${className}
      `}
      aria-expanded={isOpen}
      aria-label={isOpen ? 'Close menu' : 'Open menu'}
    >
      <div className="relative w-6 h-6">
        <span
          className={`
            absolute left-0 block w-6 h-0.5 bg-current
            transform transition-all duration-300 ease-out
            ${isOpen ? 'top-3 rotate-45' : 'top-1.5'}
          `}
        />
        <span
          className={`
            absolute left-0 top-3 block w-6 h-0.5 bg-current
            transition-opacity duration-300
            ${isOpen ? 'opacity-0' : 'opacity-100'}
          `}
        />
        <span
          className={`
            absolute left-0 block w-6 h-0.5 bg-current
            transform transition-all duration-300 ease-out
            ${isOpen ? 'top-3 -rotate-45' : 'top-4.5'}
          `}
        />
      </div>
    </button>
  );
};

// Pull-to-Refresh Container
interface PullToRefreshProps {
  onRefresh: () => Promise<void>;
  children: React.ReactNode;
  threshold?: number;
}

export const PullToRefresh: React.FC<PullToRefreshProps> = ({
  onRefresh,
  children,
  threshold = 80,
}) => {
  const [pulling, setPulling] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [pullDistance, setPullDistance] = useState(0);
  const [startY, setStartY] = useState(0);
  const { isMobile, isTouch } = useMobile();

  const handleTouchStart = (e: React.TouchEvent) => {
    if (!isMobile || refreshing) return;
    if (window.scrollY === 0) {
      setStartY(e.touches[0].clientY);
      setPulling(true);
    }
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    if (!pulling) return;
    const currentY = e.touches[0].clientY;
    const distance = Math.max(0, currentY - startY);
    setPullDistance(Math.min(distance, threshold * 1.5));
  };

  const handleTouchEnd = async () => {
    if (!pulling) return;

    if (pullDistance >= threshold) {
      setRefreshing(true);
      try {
        await onRefresh();
      } finally {
        setRefreshing(false);
      }
    }

    setPulling(false);
    setPullDistance(0);
  };

  const progress = Math.min(pullDistance / threshold, 1);

  return (
    <div
      onTouchStart={handleTouchStart}
      onTouchMove={handleTouchMove}
      onTouchEnd={handleTouchEnd}
      className="relative"
    >
      {/* Pull indicator */}
      <div
        className={`
          absolute left-0 right-0 flex items-center justify-center
          transition-transform duration-200
          ${pulling || refreshing ? 'visible' : 'invisible'}
        `}
        style={{
          top: -40,
          transform: `translateY(${pullDistance}px)`,
        }}
      >
        <div
          className={`
            w-8 h-8 rounded-full border-2 border-primary-500
            ${refreshing ? 'animate-spin' : ''}
          `}
          style={{
            borderTopColor: 'transparent',
            transform: `rotate(${progress * 360}deg)`,
          }}
        />
      </div>

      {/* Content */}
      <div
        style={{
          transform: pulling ? `translateY(${pullDistance}px)` : undefined,
          transition: pulling ? 'none' : 'transform 0.2s ease-out',
        }}
      >
        {children}
      </div>
    </div>
  );
};

// Swipeable Actions (for list items)
interface SwipeableProps {
  onSwipeLeft?: () => void;
  onSwipeRight?: () => void;
  leftAction?: React.ReactNode;
  rightAction?: React.ReactNode;
  children: React.ReactNode;
  threshold?: number;
}

export const Swipeable: React.FC<SwipeableProps> = ({
  onSwipeLeft,
  onSwipeRight,
  leftAction,
  rightAction,
  children,
  threshold = 80,
}) => {
  const [startX, setStartX] = useState(0);
  const [offsetX, setOffsetX] = useState(0);
  const [swiping, setSwiping] = useState(false);

  const handleTouchStart = (e: React.TouchEvent) => {
    setStartX(e.touches[0].clientX);
    setSwiping(true);
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    if (!swiping) return;
    const currentX = e.touches[0].clientX;
    const diff = currentX - startX;

    // Limit swipe distance
    const maxSwipe = threshold * 1.5;
    const clampedDiff = Math.max(-maxSwipe, Math.min(maxSwipe, diff));
    setOffsetX(clampedDiff);
  };

  const handleTouchEnd = () => {
    if (Math.abs(offsetX) >= threshold) {
      if (offsetX > 0 && onSwipeRight) {
        onSwipeRight();
      } else if (offsetX < 0 && onSwipeLeft) {
        onSwipeLeft();
      }
    }
    setOffsetX(0);
    setSwiping(false);
  };

  return (
    <div className="relative overflow-hidden">
      {/* Left action (revealed when swiping right) */}
      {leftAction && (
        <div className="absolute inset-y-0 left-0 flex items-center bg-success-500 text-white px-4">
          {leftAction}
        </div>
      )}

      {/* Right action (revealed when swiping left) */}
      {rightAction && (
        <div className="absolute inset-y-0 right-0 flex items-center bg-danger-500 text-white px-4">
          {rightAction}
        </div>
      )}

      {/* Content */}
      <div
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        className="relative bg-white dark:bg-gray-800"
        style={{
          transform: `translateX(${offsetX}px)`,
          transition: swiping ? 'none' : 'transform 0.2s ease-out',
        }}
      >
        {children}
      </div>
    </div>
  );
};

export default BottomNav;
