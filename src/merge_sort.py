"""Kararlı ve anahtar fonksiyonu destekleyen birleştirmeli sıralama."""

from collections.abc import Callable, Sequence
from typing import Any, TypeVar

T = TypeVar("T")


def merge_sort(items: Sequence[T], *, key: Callable[[T], Any] | None = None) -> list[T]:
    """Yeni bir sıralı liste döndür; eşit anahtarların giriş sırasını koru.

    Varsayılan anahtar öğenin kendisidir; (x, y) noktaları böylece önce x,
    sonra y koordinatına göre sıralanır. Girdi değiştirilmez.
    """
    key_function = key if key is not None else lambda item: item
    # Anahtarları yalnızca bir kez hesapla ve öğelerle birlikte taşı.
    values = [(key_function(item), item) for item in items]
    buffer = values.copy()
    n = len(values)
    width = 1
    while width < n:
        for start in range(0, n, 2 * width):
            middle = min(start + width, n)
            end = min(start + 2 * width, n)
            left, right = start, middle
            for dest in range(start, end):
                if left < middle and (right >= end or not values[right][0] < values[left][0]):
                    buffer[dest] = values[left]
                    left += 1
                else:
                    buffer[dest] = values[right]
                    right += 1
        values, buffer = buffer, values
        width *= 2
    return [item for _, item in values]
