import React from 'react';
import { clsx } from 'clsx';

export type BadgeVariant = 'success' | 'warning' | 'danger' | 'info' | 'gray';
export type BadgeSize = 'sm' | 'md' | 'lg';

export interface BadgeProps {
  children: React.ReactNode;
  variant?: BadgeVariant;
  size?: BadgeSize;
  dot?: boolean;
  className?: string;
}

const variantStyles: Record<BadgeVariant, string> = {
  success: 'bg-success-50 text-success-700',
  warning: 'bg-warning-50 text-warning-700',
  danger: 'bg-danger-50 text-danger-700',
  info: 'bg-primary-50 text-primary-700',
  gray: 'bg-gray-100 text-gray-700',
};

const dotStyles: Record<BadgeVariant, string> = {
  success: 'bg-success-500',
  warning: 'bg-warning-500',
  danger: 'bg-danger-500',
  info: 'bg-primary-500',
  gray: 'bg-gray-400',
};

const sizeStyles: Record<BadgeSize, string> = {
  sm: 'px-2 py-0.5 text-xs',
  md: 'px-2.5 py-0.5 text-xs',
  lg: 'px-3 py-1 text-sm',
};

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'gray',
  size = 'md',
  dot = false,
  className,
}) => {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full font-medium',
        variantStyles[variant],
        sizeStyles[size],
        className
      )}
    >
      {dot && (
        <span
          className={clsx(
            'w-1.5 h-1.5 rounded-full mr-1.5',
            dotStyles[variant]
          )}
        />
      )}
      {children}
    </span>
  );
};

// Status-specific badges
export const StatusBadge: React.FC<{ status: string; className?: string }> = ({ status, className }) => {
  const getVariant = (): BadgeVariant => {
    switch (status.toLowerCase()) {
      case 'available':
      case 'completed':
      case 'success':
      case 'active':
        return 'success';
      case 'busy':
      case 'in_progress':
      case 'running':
      case 'assigned':
        return 'info';
      case 'pending':
      case 'paused':
      case 'blocked':
        return 'warning';
      case 'failed':
      case 'error':
      case 'unavailable':
      case 'cancelled':
      case 'offline':
        return 'danger';
      default:
        return 'gray';
    }
  };

  return (
    <Badge variant={getVariant()} dot className={className}>
      {status.replace(/_/g, ' ')}
    </Badge>
  );
};

export const PriorityBadge: React.FC<{ priority: string; className?: string }> = ({ priority, className }) => {
  const getVariant = (): BadgeVariant => {
    switch (priority.toLowerCase()) {
      case 'critical':
        return 'danger';
      case 'high':
        return 'warning';
      case 'normal':
        return 'info';
      case 'low':
        return 'gray';
      default:
        return 'gray';
    }
  };

  return (
    <Badge variant={getVariant()} className={className}>
      {priority}
    </Badge>
  );
};

export default Badge;
