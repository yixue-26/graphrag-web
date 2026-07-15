import { Layout } from "antd";
import { Sidebar } from "./components/Sidebar";
import { SearchPage } from "./pages/SearchPage";

const { Sider, Content } = Layout;

export default function App() {
  return (
    <Layout style={{ height: "100vh" }}>
      <Sider
        width={300}
        theme="light"
        breakpoint="lg"
        collapsedWidth={0}
        style={{ borderRight: "1px solid #f0f0f0", overflow: "auto", height: "100vh" }}
      >
        <Sidebar />
      </Sider>
      <Content style={{ display: "flex", flexDirection: "column", minHeight: 0 }}>
        <SearchPage />
      </Content>
    </Layout>
  );
}
