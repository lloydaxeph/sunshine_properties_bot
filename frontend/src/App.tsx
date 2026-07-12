import { ChatWindow } from "./features/chat/components/ChatWindow";

function App(): React.JSX.Element {
  return (
    <main className="flex min-h-dvh items-center justify-center bg-gray-100 sm:p-4">
      <ChatWindow />
    </main>
  );
}

export default App;
