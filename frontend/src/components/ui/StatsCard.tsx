import React from 'react';
import { clsx } from 'clsx';

export interface StatsCardProps {
  title: string;
  value: string | number;
  icon?: React.ReactNode;
  change?: {
    value: number;
    type: 'increase' | 'decrease';
  };
  className?: string;
  variant?: 'default' | 'primary' | 'success' | 'warning' | 'danger';
}

const variantStyles: Record<string, { bg: string; icon: string }> = {
  default: { bg: 'bg-gray-100', icon: 'text-gray-600' },
  primary: { bg: 'bg-primary-100', icon: 'text-primary-600' },
  success: { bg: 'bg-success-50', icon: 'text-success-500' },
  warning: { bg: 'bg-warning-50', icon: 'text-warning-500' },
  danger: { bg: 'bg-danger-50', icon: 'text-danger-500' },
};

export const StatsCard: React.FC<StatsCardProps> = ({
  title,
  value,
  icon,
  change,
  className,
  variant = 'default',
}) => {
  const styles = variantStyles[variant];

  return (
    <div className={clsx('bg-white rounded-lg shadow-sm border border-gray-200 p-6', className)}>
      <div className="flex items-center">
        {icon && (
          <div className={clsx('flex-shrink-0 rounded-lg p-3', styles.bg)}>
            <div className={clsx('h-6 w-6', styles.icon)}>{icon}</div>
          </div>
        )}
        <div className={clsx(icon && 'ml-4')}>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <div className="flex items-baseline">
            <p className="text-2xl font-semibold text-gray-900">{value}</p>
            {change && (
              <span
                className={clsx(
                  'ml-2 text-sm font-medium',
                  change.type === 'increase' ? 'text-success-500' : 'text-danger-500'
                )}
              >
                {change.type === 'increase' ? '↑' : '↓'} {Math.abs(change.value)}%
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default StatsCard;
