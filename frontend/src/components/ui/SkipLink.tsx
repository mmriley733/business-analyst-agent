/**
 * Skip Link Component
 *
 * Accessibility component for keyboard navigation.
 */

import React from 'react';
import { useSkipLink } from '../../hooks';

interface SkipLinkProps {
  targetId?: string;
  label?: string;
}

export const SkipLink: React.FC<SkipLinkProps> = ({
  targetId = 'main-content',
  label = 'Skip to main content',
}) => {
  const skipToContent = useSkipLink(targetId);

  return (
    <a
      href={`#${targetId}`}
      onClick={(e) => {
        e.preventDefault();
        skipToContent();
      }}
      className="
        sr-only focus:not-sr-only
        fixed top-4 left-4 z-[100]
        px-4 py-2 bg-primary-600 text-white
        font-medium rounded-lg shadow-lg
        focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2
      "
    >
      {label}
    </a>
  );
};

export default SkipLink;
