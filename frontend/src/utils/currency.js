/**
 * Enterprise Indonesian Rupiah (IDR) Currency Formatter
 *
 * Requirements:
 * - Locale: id-ID
 * - Currency: IDR
 * - No decimal fractions
 * - Handle null, undefined, and non-numeric safely
 *
 * Expected: Rp 5.396.140
 */

const IDR_FORMATTER = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
  minimumFractionDigits: 0,
});

/**
 * Format a number as Indonesian Rupiah
 * @param {number|string|null|undefined} value
 * @returns {string} Formatted Rupiah string, e.g. "Rp 5.396.140"
 */
export function formatIDR(value) {
  if (value === null || value === undefined || value === '') {
    return 'Rp 0';
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return 'Rp 0';
  }
  try {
    return IDR_FORMATTER.format(num).replace(/\s/g, ' ');
  } catch {
    return 'Rp 0';
  }
}

export const formatRupiah = (value) => {
  const number = Number(value || 0);
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0
  }).format(Number.isFinite(number) ? number : 0);
};

/**
 * Format a number with thousand separators only (no currency symbol)
 * @param {number|string|null|undefined} value
 * @returns {string} e.g. "5.396.140"
 */
export function formatNumber(value) {
  if (value === null || value === undefined || value === '') {
    return '0';
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return '0';
  }
  return new Intl.NumberFormat('id-ID').format(num);
}

/**
 * Parse an IDR-formatted string back to a number
 * @param {string} value
 * @returns {number}
 */
export function parseIDR(value) {
  if (!value || typeof value !== 'string') {
    return 0;
  }
  const cleaned = value
    .replace(/Rp\s?/gi, '')
    .replace(/\./g, '')
    .replace(/,/g, '.')
    .trim();
  const num = Number(cleaned);
  return Number.isNaN(num) ? 0 : num;
}

/**
 * Short format for compact displays (e.g. "Rp 5,4jt" for millions)
 * @param {number|string|null|undefined} value
 * @returns {string}
 */
export function formatIDRCompact(value) {
  if (value === null || value === undefined || value === '') {
    return 'Rp 0';
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return 'Rp 0';
  }
  const abs = Math.abs(num);
  if (abs >= 1_000_000_000) {
    return `Rp ${(num / 1_000_000_000).toFixed(1)}M`;
  }
  if (abs >= 1_000_000) {
    return `Rp ${(num / 1_000_000).toFixed(1)}jt`;
  }
  if (abs >= 1_000) {
    return `Rp ${(num / 1_000).toFixed(1)}rb`;
  }
  return formatIDR(num);
}

export default {
  formatIDR,
  formatRupiah,
  formatNumber,
  parseIDR,
  formatIDRCompact,
};
