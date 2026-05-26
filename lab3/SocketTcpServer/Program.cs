// МНОГОПОТОЧНЫЙ TCP - СЕРВЕР прослушивает (в бесконечном цикле) все входящие подключения по порту
using System;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using Microsoft.Data.Sqlite;

namespace AppTcpServer
{
    public class ClientObject // наш класс ClientObject, который будет представлять отдельное подключение
    {
        public TcpClient client;
        public ClientObject(TcpClient tcpClient)
        {
            client = tcpClient;
        }

        public void Process()
{
    NetworkStream? stream = null;
    try
    {
        stream = client.GetStream();
        // Используем 1024 байта, 64 слишком мало для сетевых пакетов
        byte[] data = new byte[64]; 

        string dbPath = "MyDatabase.db";
        string connectionString = $"Data Source={dbPath}";

        while (true)
        {
            StringBuilder builder = new StringBuilder();
            int bytes = 0;

            // Читаем ПЕРВУЮ порцию данных (это заблокирует поток до прихода сообщения)
            try {
                bytes = stream.Read(data, 0, data.Length);
            } catch { break; } // Если клиент резко закрыл связь

            if (bytes == 0) break; // Клиент отключился штатно

            builder.Append(Encoding.Unicode.GetString(data, 0, bytes));

            // Дочитываем остальное, если сообщение было длинным
            while (stream.DataAvailable)
            {
                bytes = stream.Read(data, 0, data.Length);
                builder.Append(Encoding.Unicode.GetString(data, 0, bytes));
            }

            string fullMessage = builder.ToString();
            Console.WriteLine($"[SERVER] Получено: {fullMessage}"); // ТЕПЕРЬ ДОЛЖНО ВЫВОДИТЬСЯ

            if (!fullMessage.Contains(':')) continue;

            string[] parts = fullMessage.Split(':');
            string user = parts[0].Trim();
            string info = parts.Length > 1 ? parts[1].Trim() : "";

            string responseTable = "";
            
            // Работа с БД
            using (var connection = new SqliteConnection(connectionString))
            {
                connection.Open();
                
                // Создаем таблицу если нет
                string createTable = "CREATE TABLE IF NOT EXISTS UsersData (ID INTEGER PRIMARY KEY AUTOINCREMENT, UserName TEXT, Message TEXT)";
                using (var cmd = new SqliteCommand(createTable, connection)) cmd.ExecuteNonQuery();

                // Вставка
                using (var insertCmd = new SqliteCommand("INSERT INTO UsersData (UserName, Message) VALUES (@u, @m)", connection))
                {
                    insertCmd.Parameters.AddWithValue("@u", user);
                    insertCmd.Parameters.AddWithValue("@m", info);
                    insertCmd.ExecuteNonQuery();
                }

                // Чтение (последние 5 записей, чтобы не перегружать буфер)
                responseTable = "\n--- ПОСЛЕДНИЕ СООБЩЕНИЯ ---\n";
                using (var selectCmd = new SqliteCommand("SELECT UserName, Message FROM UsersData ORDER BY ID DESC LIMIT 5", connection))
                {
                    using (var reader = selectCmd.ExecuteReader())
                    {
                        while (reader.Read())
                        {
                            responseTable += $"{reader.GetString(0)}: {reader.GetString(1)}\n";
                        }
                    }
                }
            }

            // Отправка клиенту
            byte[] responseData = Encoding.Unicode.GetBytes(responseTable);
            stream.Write(responseData, 0, responseData.Length);
            Console.WriteLine("[SERVER] Ответ отправлен.");
        }
    }
    catch (Exception ex)
    {
        Console.WriteLine($"[ERROR] Ошибка в Process: {ex.Message}");
    }
    finally
    {
        stream?.Close();
        client?.Close();
    }
}
    }


    class Program
    {
        const int port = 8888;
        static TcpListener listener;
        static void Main(string[] args)
        {
            try
            {
                listener = new TcpListener(IPAddress.Parse("127.0.0.1"), port); // прослушивает входящие подключения по определенному порту
                listener.Start(); // запуск сервера
                Console.WriteLine("Ожидание подключений...");

                while (true)
                {
                    // к серверу обращается клиент, поэтому  методом AcceptTcpClient() создем объект класса TcpClient, который будет использоваться для взаимодействия с подключенным клиентом.
                    TcpClient client = listener.AcceptTcpClient(); // подключение нового клиента. Метод AcceptTcpClient() блокируют выполняющий поток, пока сервер не обслужит подключенного клиента. 
                    // Затем через методы, определенные в классах TcpClient и Socket, можно взаимодействовать с подключенным клиентом: получать от него данные или, наоборот, отправлять ему.
                    ClientObject clientObject = new ClientObject(client);
                    // Создаем объект класса ClientObject и новый поток, который запускает метод Process объекта ClientObject, 
                    // где  и происходит получение и отправка сообщений. 

                    // создаем новый поток для обслуживания нового клиента
                    Thread clientThread = new Thread(new ThreadStart(clientObject.Process));
                    clientThread.Start();
                    // Таким образом, сервер сможет одновременно обрабатывать сразу несколько запросов.
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine(ex.Message);
            }
            finally
            {
                if (listener != null)
                    listener.Stop(); // завершение работы сервера
            }
        }
    }
}
