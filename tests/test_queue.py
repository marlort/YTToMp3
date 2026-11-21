from core.models import ItemStatus
from core.queue_manager import QueueManager

URLS = [
    "https://www.youtube.com/watch?v=aaaaaaaaaaa",
    "https://www.youtube.com/watch?v=bbbbbbbbbbb",
    "https://www.youtube.com/watch?v=ccccccccccc",
]


def test_add_multiple_preserves_order():
    queue = QueueManager()
    result = queue.add_urls(URLS)
    assert len(result.added) == 3
    assert [item.url for item in queue.items()] == URLS
    assert queue.count() == 3


def test_rejects_duplicates_and_invalid_urls():
    queue = QueueManager()
    queue.add_urls([URLS[0]])
    result = queue.add_urls(
        [
            URLS[0],  # duplicate
            "https://youtu.be/aaaaaaaaaaa",  # duplicate in another form
            "not a url",
        ]
    )
    assert result.added == []
    assert len(result.rejected) == 3
    assert "ซ้ำ" in result.rejected[0][1]
    assert queue.count() == 1


def test_remove_clear_and_replace_url():
    queue = QueueManager()
    added = queue.add_urls(URLS).added
    events = []
    queue.subscribe(lambda event, payload: events.append(event))

    assert queue.remove(added[1].id).url == URLS[1]
    assert queue.count() == 2
    assert queue.replace_url(added[0].id, "https://youtu.be/zzzzzzzzzzz") is not None
    assert queue.items()[0].url == "https://www.youtube.com/watch?v=zzzzzzzzzzz"

    queue.clear()
    assert queue.count() == 0
    assert "items_changed" in events
    assert "item_removed" in events
    assert "item_updated" in events


def test_eligible_items_reflect_status():
    queue = QueueManager()
    items = queue.add_urls(URLS).added
    queue.update(items[0].id, status=ItemStatus.COMPLETED)
    queue.update(items[1].id, status=ItemStatus.CANCELLED)
    # Completed items are skipped; failed/cancelled items can be retried.
    assert [i.id for i in queue.eligible_items()] == [items[1].id, items[2].id]
