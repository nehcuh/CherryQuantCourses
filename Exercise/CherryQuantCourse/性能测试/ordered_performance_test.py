import time
import random
from pymongo import MongoClient, ASCENDING
from datetime import datetime, timedelta
import pandas as pd

class OrderedPerformanceTest:
    def __init__(self, db_name='performance_test'):
        self.client = MongoClient('localhost', 27017)
        self.db = self.client[db_name]
        self.collection = self.db.klines

    def generate_test_data(self, num_records=10000):
        """生成测试数据"""
        symbols = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'AMZN']
        start_date = datetime(2024, 1, 1)

        records = []
        for i in range(num_records):
            symbol = random.choice(symbols)
            # 生成随机日期，模拟无序插入
            random_days = random.randint(0, 365)
            date = start_date + timedelta(days=random_days)

            record = {
                'symbol': symbol,
                'date': int(date.strftime('%Y%m%d')),
                'datetime': date,
                'open': round(random.uniform(100, 500), 2),
                'high': round(random.uniform(100, 500), 2),
                'low': round(random.uniform(100, 500), 2),
                'close': round(random.uniform(100, 500), 2),
                'volume': random.randint(1000, 1000000)
            }
            records.append(record)

        return records

    def setup_indexes(self):
        """设置索引"""
        # 删除现有索引
        self.collection.drop_indexes()

        # 创建日期索引
        self.collection.create_index([('date', ASCENDING)])
        print("日期索引创建完成")

    def test_ordered_insert_performance(self, records):
        """测试有序插入性能"""
        print("=== 有序插入测试 ===")

        # 按日期排序
        sorted_records = sorted(records, key=lambda x: x['date'])

        start_time = time.time()

        # 使用 ordered=True
        from pymongo import UpdateOne
        operations = []
        for record in sorted_records:
            operations.append(
                UpdateOne(
                    {'symbol': record['symbol'], 'date': record['date']},
                    {'$set': record},
                    upsert=True
                )
            )

        result = self.collection.bulk_write(operations, ordered=True)
        ordered_time = time.time() - start_time

        print(f"有序插入耗时: {ordered_time:.4f}秒")
        print(f"插入记录数: {len(records)}")
        return ordered_time

    def test_unordered_insert_performance(self, records):
        """测试无序插入性能"""
        print("=== 无序插入测试 ===")

        start_time = time.time()

        # 使用 ordered=False
        from pymongo import UpdateOne
        operations = []
        for record in records:
            operations.append(
                UpdateOne(
                    {'symbol': record['symbol'], 'date': record['date']},
                    {'$set': record},
                    upsert=True
                )
            )

        result = self.collection.bulk_write(operations, ordered=False)
        unordered_time = time.time() - start_time

        print(f"无序插入耗时: {unordered_time:.4f}秒")
        print(f"插入记录数: {len(records)}")
        return unordered_time

    def test_query_performance(self, query_date_range):
        """测试查询性能"""
        print("=== 查询性能测试 ===")

        start_date, end_date = query_date_range

        # 测试日期范围查询
        start_time = time.time()
        result = list(self.collection.find({
            'date': {'$gte': start_date, '$lte': end_date}
        }).sort('date', ASCENDING))
        query_time = time.time() - start_time

        print(f"日期范围查询耗时: {query_time:.4f}秒")
        print(f"查询结果数量: {len(result)}")
        print(f"查询日期范围: {start_date} - {end_date}")

        return query_time, len(result)

    def analyze_storage_pattern(self):
        """分析存储模式"""
        print("=== 存储模式分析 ===")

        # 获取前几条记录查看存储顺序
        sample_records = list(self.collection.find().limit(5).sort('_id', ASCENDING))

        print("按_id排序的前5条记录:")
        for i, record in enumerate(sample_records):
            print(f"  {i+1}. _id: {record['_id']}, date: {record['date']}, symbol: {record['symbol']}")

    def run_comprehensive_test(self, num_records=5000):
        """运行综合测试"""
        print(f"开始性能测试，记录数: {num_records}")
        print("=" * 50)

        # 准备测试数据
        test_data = self.generate_test_data(num_records)

        # 设置索引
        self.setup_indexes()

        # 清空集合
        self.collection.delete_many({})

        # 测试无序插入性能
        unordered_insert_time = self.test_unordered_insert_performance(test_data)

        # 分析存储模式
        self.analyze_storage_pattern()

        # 测试查询性能
        query_date_range = (20240101, 20240331)  # 第一季度
        query_time_after_unordered, count1 = self.test_query_performance(query_date_range)

        print("\n" + "=" * 50)

        # 清空集合重新测试有序插入
        self.collection.delete_many({})

        # 测试有序插入性能
        ordered_insert_time = self.test_ordered_insert_performance(test_data)

        # 测试查询性能
        query_time_after_ordered, count2 = self.test_query_performance(query_date_range)

        print("\n" + "=" * 50)
        print("=== 性能对比总结 ===")
        print(f"无序插入耗时: {unordered_insert_time:.4f}秒")
        print(f"有序插入耗时: {ordered_insert_time:.4f}秒")
        print(f"插入性能提升: {(ordered_insert_time - unordered_insert_time)/ordered_insert_time*100:.1f}%")

        print(f"无序插入后查询耗时: {query_time_after_unordered:.4f}秒")
        print(f"有序插入后查询耗时: {query_time_after_ordered:.4f}秒")
        print(f"查询性能差异: {abs(query_time_after_unordered - query_time_after_ordered):.6f}秒")

        if abs(query_time_after_unordered - query_time_after_ordered) < 0.001:
            print("✅ 查询性能几乎无差异")
        else:
            print("⚠️  查询性能有微小差异")

if __name__ == "__main__":
    tester = OrderedPerformanceTest()
    tester.run_comprehensive_test(5000)
