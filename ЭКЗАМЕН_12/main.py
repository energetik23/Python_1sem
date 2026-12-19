#Всем читающим прекрасного утра субботы, чтение джейсон
import json


class Product:
    """товар, название, категория"""

    def __init__(self, sku, name, category):
        self.product_sku = sku
        self.product_name = name
        self.category = category

    def show(self):
        return self.product_sku + " " + self.product_name

    def __str__(self):
        return self.show()

    # одинак. артикулы считаем 1 товаром
    def __eq__(self, other):
        if not isinstance(other, Product):
            return False
        return self.product_sku == other.product_sku


class Operation(Product):
    """Доп. характеристики операции"""

    def __init__(self, data):
        sku = data["product_sku"]
        name = data["product_name"]
        category = data.get("category", "")
        super().__init__(sku, name, category)

        # id приватный, снаружи берём через get_id()
        self.__transaction_id = data["transaction_id"]
        self.warehouse_zone = data["warehouse_zone"]
        self.movement_type = data["movement_type"]
        self.quantity = data["quantity"]
        self.unit_price = data["unit_price"]
        self.operator_name = data["operator_name"]
        # IN - поставщик, OUT - клиент, у TRANSFER обычно null
        self.supplier_or_client = data.get("supplier_or_client")

    def get_id(self):
        return self.__transaction_id

    def calc_cost(self):
        # стоимость 1 операции - кол-во товара * на цену 1 единицы
        return self.quantity * self.unit_price

    def __str__(self):
        who = self.supplier_or_client
        if who is None:
            who = "нет"
        return self.get_id() + " " + self.movement_type + " " + self.show() + ", контрагент: " + who

    # операции равны, если у них 1 id - сравниваем кароче
    def __eq__(self, other):
        if not isinstance(other, Operation):
            return False
        return self.get_id() == other.get_id()


def read_data(filename):
    # самост. закрытие файла
    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data


def create_operations(data):
    # цикл для прохода по операциям в джейсоне
    operations = []
    for row in data:
        operation = Operation(row)
        if operation in operations:
            continue
        operations.append(operation)
    return operations


def count_by_type_and_zone(operations):
    by_type = {"IN": 0, "OUT": 0, "TRANSFER": 0}
    by_zone = {}

    for op in operations:
        move = op.movement_type
        if move in by_type:
            by_type[move] = by_type[move] + 1
        else:
            by_type[move] = 1

        zone = op.warehouse_zone
        if zone in by_zone:
            by_zone[zone] = by_zone[zone] + 1
        else:
            by_zone[zone] = 1

    return by_type, by_zone


def calculate_balances(operations):
    # остаток = сумма IN - сумма OUT
    # TRANSFER на общ. ост. не влияет
    incoming = {}
    outgoing = {}
    sku_list = []

    for op in operations:
        sku = op.product_sku
        if sku not in sku_list:
            sku_list.append(sku)

        if op.movement_type == "IN":
            incoming[sku] = incoming.get(sku, 0) + op.quantity
        elif op.movement_type == "OUT":
            outgoing[sku] = outgoing.get(sku, 0) + op.quantity

    balances = []
    for sku in sku_list:
        inn = incoming.get(sku, 0)
        out = outgoing.get(sku, 0)
        balances.append({
            "артикул": sku,
            "остаток": inn - out
        })
    return balances


def find_max_incoming(operations):
    # только IN, сумма = quantity * unit_price
    sums = {}
    names = {}

    for op in operations:
        if op.movement_type != "IN":
            continue
        sku = op.product_sku
        if sku in sums:
            sums[sku] = sums[sku] + op.calc_cost()
        else:
            sums[sku] = op.calc_cost()
            names[sku] = op.product_name

    best_sku = None
    best_sum = 0
    for sku in sums:
        if sums[sku] > best_sum:
            best_sum = sums[sku]
            best_sku = sku

    return {
        "артикул": best_sku,
        "название": names.get(best_sku),
        "сумма": best_sum
    }


def find_operators(operations):
    # кто сделал больше операций, и кто больше отгрузил (только OUT)
    counts = {}
    out_sums = {}

    for op in operations:
        name = op.operator_name
        if name in counts:
            counts[name] = counts[name] + 1
        else:
            counts[name] = 1

        if op.movement_type == "OUT":
            if name in out_sums:
                out_sums[name] = out_sums[name] + op.calc_cost()
            else:
                out_sums[name] = op.calc_cost()

    best_name = None
    best_count = -1
    for name in counts:
        if counts[name] > best_count:
            best_count = counts[name]
            best_name = name

    best_out_name = None
    best_out_sum = -1
    for name in out_sums:
        if out_sums[name] > best_out_sum:
            best_out_sum = out_sums[name]
            best_out_name = name

    return best_name, best_count, best_out_name, best_out_sum


def save_result(filename, result):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=4)


def main():
    #проверииии
    try:
        data = read_data("V_12_data.json")
        operations = create_operations(data)
    except FileNotFoundError:
        print("Файл не найден")
        return
    except json.JSONDecodeError:
        print("Файл повреждён или это не json")
        return
    except KeyError as error:
        print("Нет нужного поля:", error)
        return

    if len(operations) > 0:
        print("Пример операции:", operations[0])

    by_type, by_zone = count_by_type_and_zone(operations)
    balances = calculate_balances(operations)
    max_incoming = find_max_incoming(operations)
    op_name, op_count, out_name, out_sum = find_operators(operations)

    result = {
        "операции_по_типам": by_type,
        "операции_по_зонам": by_zone,
        "остатки": balances,
        "max_приход": max_incoming,
        "оператор_больше_всего_операций": {
            "имя": op_name,
            "кол-во": op_count
        },
        "оператор_больше_всего_отгрузил": {
            "имя": out_name,
            "сумма": out_sum
        }
    }

    save_result("result.json", result)

    print("Операции по типам:", by_type)
    print("Операции по зонам:", by_zone)
    print("Остатки:")
    for row in balances:
        print(row["артикул"], row["остаток"])
    print("Самый большой приход:", max_incoming["артикул"], max_incoming["название"], max_incoming["сумма"])
    print("Больше всего операций:", op_name, op_count)
    print("Больше всего отгрузил:", out_name, out_sum)
    print("Результат записан в result.json")


if __name__ == "__main__":
    main()
