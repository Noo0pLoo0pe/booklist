from conftest import engine

# 测试是否连接到 postgresql
def test_connected_pg_connected():
    assert engine.dialect.name == "postgresql", f"测试跑在 {engine.dialect.name} 上，不是 postgresql"
