# Персистентные структуры данных

[Справочник API с сигнатурами и сложностью операций](API.md).

Python-библиотека для работы с персистентным массивом, двусвязным списком и ассоциативным массивом.

## Установка

Требуется Python 3.10 или новее. Откройте терминал в корне проекта (там, где находится `pyproject.toml`).

Обычная установка:

```shell
python -m pip install .
```

Для разработки используйте установку в редактируемом режиме: изменения исходников будут доступны без переустановки.

```shell
python -m pip install -e .
```

## Как пользоваться библиотекой

Импортируйте классы из `persistent_structures` и вызывайте методы у экземпляров.

```python
from persistent_structures import PersistentArray, PersistentLinkedList, PersistentMap
```

Конструктор без аргументов создаёт пустую структуру. Методы изменения, например `append()` и `remove()`, возвращают новую версию. Присваивание по индексу или ключу переключает текущую версию экземпляра и сохраняет предыдущую в истории.

### Динамический массив

```python
array = PersistentArray().append(10).append(20)
array[0] = 99
shorter = array.pop()

assert len(array) == 2
assert array[0] == 99
assert list(shorter) == [99]
```

`pop()` возвращает версию без последнего элемента.

### Двусвязный список

```python
linked = PersistentLinkedList().append("B").prepend("A")
cursor = linked.first()
assert cursor.next().value == "B"

updated = linked.insert_after(cursor, "X")
assert list(updated) == ["A", "X", "B"]
assert list(reversed(updated)) == ["B", "X", "A"]
assert len(updated) == 3

shorter = updated.remove(updated.last())
assert list(shorter) == ["A", "X"]
```

`first()` и `last()` возвращают курсоры на края списка или `None` для пустого списка. Методы курсора `next()` и `previous()` возвращают соседний курсор или `None` на границе. Для `insert_before()`, `insert_after()` и `remove()` используйте курсор той версии, у которой вызываете метод.

### Ассоциативный массив

```python
mapping = PersistentMap()
mapping["b"] = 2
mapping["a"] = 1
mapping["a"] = 99
shorter = mapping.remove("b")

assert len(mapping) == 2
assert mapping["a"] == 99
assert list(mapping) == ["a", "b"]
assert list(shorter.items()) == [("a", 99)]
```

Присваивание по ключу добавляет ключ или заменяет его значение. Ключи и пары перебираются в порядке сравнения ключей.

### История версий

`undo()` переключает экземпляр на предыдущую версию, а `redo()` возвращает следующую версию после отмены. Если переходить некуда, текущая версия сохраняется. Новое присваивание после отмены начинает новую ветку и сбрасывает возможность повтора.

```python
mmap = PersistentMap()
mmap["key"] = "old"
mmap["key"] = "new"

mmap.undo()
assert mmap["key"] == "old"

mmap.redo()
assert mmap["key"] == "new"

mmap.undo()
mmap["key"] = "another"
mmap.redo()
assert mmap["key"] == "another"
```

Методы, которые возвращают новую версию, позволяют сохранить несколько веток отдельно. У каждой возвращённой версии своя история, в которой можно вернуться к исходному состоянию.

```python
base = PersistentLinkedList().append("A")
left = base.append("B")
right = base.append("C")

left.undo()
assert list(left) == ["A"]
assert list(right) == ["A", "C"]

left.redo()
assert list(left) == ["A", "B"]
assert list(base) == ["A"]
```

Обычное присваивание `alias = mmap` даёт второе имя тому же экземпляру. Через оба имени видна одна текущая версия.


### Дерево версий и переход по ID

Начальная версия имеет ID `0`. Каждая новая версия получает следующий целый ID в дереве этой структуры. При ветвлении ID не переиспользуются. Старая ветка остаётся в дереве, даже если новое изменение сбросило переход через `redo()`.

- `version_tree()` возвращает дерево версий строкой. Выведите его через `print()`. Звёздочка отмечает текущую версию.
- `current_version_id()` возвращает ID текущей версии целым числом.
- `checkout(version_id)` переключает экземпляр на выбранную версию без создания новой. Неизвестный ID вызывает `KeyError`. После перехода `undo()` ведёт к родителю выбранной версии, а цепочка `redo()` сбрасывается.

```python
mmap = PersistentMap()
assert mmap.current_version_id() == 0

mmap["key"] = "original"     # версия 1
mmap["key"] = "first branch" # версия 2

mmap.checkout(1)
mmap["key"] = "second branch" # версия 3

print(mmap.version_tree())
assert mmap.current_version_id() == 3

mmap.checkout(2)
assert mmap["key"] == "first branch"
assert mmap.current_version_id() == 2
```

Вывод перед переходом к версии `2`:

```text
0
└── 1
    ├── 2
    └── 3 *
```


### Проверка переходов и последняя версия

- `can_undo()` возвращает `True`, если у текущей версии есть родитель.
- `can_redo()` возвращает `True`, если можно повторить отменённый переход.
- `checkout_latest()` переключает экземпляр на версию с наибольшим ID во всём дереве. Как и `checkout()`, этот переход сбрасывает цепочку повтора и сохраняет дерево версий.

После примера выше текущая версия имеет ID `2`, а последняя созданная версия имеет ID `3`.

```python
assert mmap.can_undo()
assert not mmap.can_redo()

mmap.checkout_latest()
assert mmap.current_version_id() == 3

if mmap.can_undo():
    mmap.undo()
assert mmap.current_version_id() == 1

if mmap.can_redo():
    mmap.redo()
assert mmap.current_version_id() == 3
```


### Родитель, предки, дети и удаление ветки

`undo()` переходит к родителю и запоминает версию, с которой ушли. После нескольких отмен `redo()` возвращает отменённые переходы по одному, начиная с последнего. Новое изменение сбрасывает цепочку повтора. В примере с `"old"`, `"new"` и `"another"` остаются три версии помимо корня. Версии `2` и `3` имеют общего родителя `1`. Последний вызов `redo()` оставляет текущей версию `3`.

- `parent_version_id()` возвращает ID родителя текущей версии или `None` для корня.
- `ancestor_version_ids()` возвращает список ID от ближайшего родителя до корня. Для корня список пуст.
- `child_version_ids(version_id)` возвращает ID непосредственных детей выбранной версии в порядке возрастания. Без аргумента возвращает детей текущей версии. Для версии без детей возвращает пустой список, а неизвестный ID вызывает `KeyError`.

Поиск детей занимает `O(V)` времени, где `V` — число версий в дереве. Метод перебирает все версии и выбирает те, у которых нужный ID указан как родитель.
- `delete_branch(version_id)` удаляет указанную версию и всех её потомков. Удалённые ID больше недоступны и не используются повторно. Если удаляется версия из цепочки повтора, этот переход и последующие переходы в цепочке становятся недоступны.

Неизвестный ID при удалении вызывает `KeyError`. Попытка удалить корень или ветку, содержащую текущую версию любого живого экземпляра в этой истории, вызывает `ValueError`. Перед удалением переключите такие экземпляры на версии вне ветки.

```python
# Продолжение примера с версиями "old", "new" и "another".
assert mmap.current_version_id() == 3
assert mmap.parent_version_id() == 1
assert mmap.ancestor_version_ids() == [1, 0]
assert mmap.child_version_ids(0) == [1]
assert mmap.child_version_ids(1) == [2, 3]
assert mmap.child_version_ids(2) == []
assert mmap.child_version_ids(3) == []
assert mmap.child_version_ids() == []

mmap.delete_branch(2)
assert mmap.current_version_id() == 3
print(mmap.version_tree())
```

```text
0
└── 1
    └── 3 *
```


## Тесты

В корне проекта запустите все тесты через стандартный модуль Python `unittest`. Флаг `-v` показывает названия проверок.

```shell
python -m unittest discover -s tests -v
```

Команды для отдельных блоков:

| Блок | Команда |
| --- | --- |
| Общая история версий на всех трёх структурах | `python -m unittest -v tests.test_history` |
| Динамический массив | `python -m unittest -v tests.test_array` |
| Двусвязный список и курсоры | `python -m unittest -v tests.test_linked_list` |
| Ассоциативный массив | `python -m unittest -v tests.test_mapping` |

### Покрытие кода

Установите `coverage` и запустите прогон с измерением строк и ветвей исполнения.

```shell
python -m pip install coverage
python -m coverage run --branch --source=persistent_structures -m unittest discover -s tests -v
python -m coverage report -m
python -m coverage html
```

Текстовый отчёт показывает пропущенные строки и ветви. Для просмотра по файлам откройте `htmlcov/index.html`. Чтобы измерить покрытие одного блока, замените `discover -s tests -v` на `-v tests.test_history` или имя другого блока. Покрытие показывает, какой код выполнялся при прогоне. Корректность поведения проверяют утверждения в тестах.
