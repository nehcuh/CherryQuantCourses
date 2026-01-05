import time
import random
from datetime import datetime, timedelta
from pymongo import MongoClient, ASCENDING, UpdateOne

class RealisticPerformanceTest:
    def __init__(self, db_name='realistic_performance_test'):
        self.client = MongoClient('localhost', 27017)
        self.db = self.client[db_name]
        self.collection = self.db.klines

    def generate_realistic_market_data(self, num_symbols=50, days_per_symbol=100):
        """生成真实的金融市场数据"""
        symbols = [f"STOCK_{i:04d}" for i in range(num_symbols)]
        base_date = datetime(2024, 1, 1)

        records = []
        for symbol in symbols:
            # 为每个股票生成连续的交易日期
            for day_offset in range(days_per_symbol):
                current_date = base_date + timedelta(days=day_offset)

                # 模拟真实的价格波动
                base_price = random.uniform(50, 500)
                volatility = random.uniform(0.01, 0.05)  # 1-5%的日波动率

                open_price = base_price
                high_price = open_price * (1 + random.uniform(0, volatility))
                low_price = open_price * (1 - random.uniform(0, volatility))
                close_price = random.uniform(low_price, high_price)

                record = {
                    'symbol': symbol,
                    'date': int(current_date.strftime('%Y%m%d')),
                    'datetime': current_date,
                    'open': round(open_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'close': round(close_price, 2),
                    'volume': random.randint(10000, 10000000),
                    'timestamp': current_date.timestamp()
                }
                records.append(record)

        print(f"生成 {len(records)} 条市场数据，{num_symbols} 只股票，每只 {days_per_symbol} 天")
        return records

    def generate_unordered_batch_data(self, batch_size=10000, total_symbols=200):
        """生成无序的批量数据，模拟实时数据流"""
        symbols = [f"SYMBOL_{i:04d}" for i in range(total_symbols)]
        base_date = datetime(2024, 1, 1)

        records = []
        for _ in range(batch_size):
            symbol = random.choice(symbols)
            # 完全随机的日期，模拟无序到达的数据
            random_days = random.randint(0, 364)
            current_date = base_date + timedelta(days=random_days)

            record = {
                'symbol': symbol,
                'date': int(current_date.strftime('%Y%m%d')),
                'datetime': current_date,
                'open': round(random.uniform(10, 1000), 2),
                'high': round(random.uniform(10, 1000), 2),
                'low': round(random.uniform(10, 1000), 2),
                'close': round(random.uniform(10, 1000), 2),
                'volume': random.randint(1000, 1000000),
                'batch_id': random.randint(1, 100)
            }
            records.append(record)

        print(f"生成 {len(records)} 条无序批量数据")
        return records

    def setup_indexes(self):
        """设置优化的索引策略"""
        self.collection.drop_indexes()

        # 创建复合索引，优化常见查询模式
        self.collection.create_index([('symbol', ASCENDING), ('date', ASCENDING)], name='symbol_date_idx')
        self.collection.create_index([('date', ASCENDING)], name='date_idx')
        self.collection.create_index([('symbol', ASCENDING)], name='symbol_idx')

        print("索引创建完成: symbol_date_idx, date_idx, symbol_idx")

    def test_large_scale_performance(self, total_records=100000, batch_size=5000):
        """大规模性能测试"""
        print(f"\n=== 大规模性能测试: {total_records} 条记录，批量大小: {batch_size} ===")

        # 生成大规模无序数据
        all_records = self.generate_unordered_batch_data(total_records, total_symbols=500)

        # 清空集合
        self.collection.delete_many({})

        # 测试无序批量写入
        unordered_times = []
        for i in range(0, len(all_records), batch_size):
            batch = all_records[i:i+batch_size]

            operations = [
                UpdateOne(
                    {'symbol': r['symbol'], 'date': r['date']},
                    {'$set': r},
                    upsert=True
                ) for r in batch
            ]

            start_time = time.time()
            result = self.collection.bulk_write(operations, ordered=False)
            batch_time = time.time() - start_time
            unordered_times.append(batch_time)

            if (i // batch_size) % 5 == 0:
                print(f"无序批量 {i//batch_size + 1}: {batch_time:.3f}s")

        avg_unordered_time = sum(unordered_times) / len(unordered_times)
        total_unordered_time = sum(unordered_times)

        # 记录无序插入后的文档数量
        count_after_unordered = self.collection.count_documents({})

        # 测试无序插入后的查询性能
        query_times_unordered = []
        for _ in range(10):  # 多次查询取平均
            start_time = time.time()
            result = list(self.collection.find({
                'date': {'$gte': 20240101, '$lte': 20240331}
            }).sort('date', ASCENDING).limit(1000))
            query_time = time.time() - start_time
            query_times_unordered.append(query_time)

        avg_query_unordered = sum(query_times_unordered) / len(query_times_unordered)

        print(f"\n无序插入统计:")
        print(f"  总耗时: {total_unordered_time:.3f}s")
        print(f"  平均批量耗时: {avg_unordered_time:.3f}s")
        print(f"  插入文档数: {count_after_unordered}")
        print(f"  平均查询耗时: {avg_query_unordered:.6f}s")

        # 清空集合，测试有序插入
        self.collection.delete_many({})

        # 对数据进行排序
        sorted_records = sorted(all_records, key=lambda x: (x['symbol'], x['date']))

        ordered_times = []
        for i in range(0, len(sorted_records), batch_size):
            batch = sorted_records[i:i+batch_size]

            operations = [
                UpdateOne(
                    {'symbol': r['symbol'], 'date': r['date']},
                    {'$set': r},
                    upsert=True
                ) for r in batch
            ]

            start_time = time.time()
            result = self.collection.bulk_write(operations, ordered=True)
            batch_time = time.time() - start_time
            ordered_times.append(batch_time)

            if (i // batch_size) % 5 == 0:
                print(f"有序批量 {i//batch_size + 1}: {batch_time:.3f}s")

        avg_ordered_time = sum(ordered_times) / len(ordered_times)
        total_ordered_time = sum(ordered_times)

        # 测试有序插入后的查询性能
        query_times_ordered = []
        for _ in range(10):
            start_time = time.time()
            result = list(self.collection.find({
                'date': {'$gte': 20240101, '$lte': 20240331}
            }).sort('date', ASCENDING).limit(1000))
            query_time = time.time() - start_time
            query_times_ordered.append(query_time)

        avg_query_ordered = sum(query_times_ordered) / len(query_times_ordered)

        print(f"\n有序插入统计:")
        print(f"  总耗时: {total_ordered_time:.3f}s")
        print(f"  平均批量耗时: {avg_ordered_time:.3f}s")
        print(f"  平均查询耗时: {avg_query_ordered:.6f}s")

        # 性能对比
        print(f"\n=== 性能对比总结 ===")
        print(f"插入性能:")
        print(f"  无序总耗时: {total_unordered_time:.3f}s")
        print(f"  有序总耗时: {total_ordered_time:.3f}s")
        print(f"  性能差异: {(total_ordered_time - total_unordered_time)/total_ordered_time*100:.1f}%")

        print(f"\n查询性能:")
        print(f"  无序后查询: {avg_query_unordered:.6f}s")
        print(f"  有序后查询: {avg_query_ordered:.6f}s")
        print(f"  查询差异: {abs(avg_query_unordered - avg_query_ordered):.6f}s")

        if total_unordered_time < total_ordered_time:
            print(f"✅ 无序插入更快，性能提升: {(total_ordered_time - total_unordered_time)/total_ordered_time*100:.1f}%")
        else:
            print(f"⚠️  有序插入更快，但差异很小")

        if abs(avg_query_unordered - avg_query_ordered) < 0.0001:
            print("✅ 查询性能几乎无差异")
        else:
            print(f"⚠️  查询性能有微小差异: {abs(avg_query_unordered - avg_query_ordered):.6f}s")

    def analyze_storage_efficiency(self):
        """分析存储效率"""
        print(f"\n=== 存储效率分析 ===")

        # 获取存储统计
        stats = self.db.command('collStats', self.collection.name)

        print(f"集合大小: {stats['size'] / 1024 / 1024:.2f} MB")
        print(f"文档数量: {stats['count']}")
        print(f"平均文档大小: {stats['avgObjSize']:.2f} bytes")
        print(f"存储大小: {stats['storageSize'] / 1024 / 1024:.2f} MB")
        print(f"索引大小: {stats['totalIndexSize'] / 1024 / 1024:.2f} MB")

        # 分析前几条记录的存储顺序
        sample_records = list(self.collection.find().limit(10).sort('_id', ASCENDING))
        print(f"\n物理存储顺序 (按_id):")
        for i, record in enumerate(sample_records):
            print(f"  {i+1}. date: {record['date']}, symbol: {record['symbol']}")

if __name__ == "__main__":
    tester = RealisticPerformanceTest()
    tester.setup_indexes()

    # 运行大规模测试
    tester.test_large_scale_performance(total_records=100000, batch_size=5000)

    # 分析存储效率
    tester.analyze_storage_efficiency()
