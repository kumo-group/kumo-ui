export { cn } from "cn"

/**
 * Returns the visible page numbers and ellipses for pagination.
 *
 * @param currentPage - Current page number (1-based)
 * @param totalPages - Total number of pages
 * @returns Array of page numbers and ellipsis strings
 */
export function getPageNumbers(
  currentPage: number,
  totalPages: number
): (number | string)[] {
  const pageCount = Number.isFinite(totalPages)
    ? Math.max(0, Math.floor(totalPages))
    : 0

  if (pageCount === 0) {
    return []
  }

  const page = Number.isFinite(currentPage)
    ? Math.min(pageCount, Math.max(1, Math.floor(currentPage)))
    : 1

  const maxVisiblePages = 5
  const pages: (number | string)[] = []

  if (pageCount <= maxVisiblePages) {
    for (let i = 1; i <= pageCount; i++) {
      pages.push(i)
    }
    return pages
  }

  pages.push(1)

  if (page <= 3) {
    pages.push(2, 3, 4, "...", pageCount)
  } else if (page >= pageCount - 2) {
    pages.push("...")
    for (let i = pageCount - 3; i <= pageCount; i++) {
      pages.push(i)
    }
  } else {
    pages.push("...", page - 1, page, page + 1, "...", pageCount)
  }

  return pages
}
