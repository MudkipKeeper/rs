using System;
using System.Text;
using System.Net;
using System.Net.Sockets;
using System.Net.NetworkInformation;


namespace SocketTcpClient
{
    class Program
    {
        static void ServerResp(Socket socket)
        {
            byte[] data = new byte[256]; // буфер для ответа
            StringBuilder builder = new StringBuilder();
            int bytes = 0; // количество полученных байт

            do
            {
                bytes = socket.Receive(data, data.Length, 0); //  Получение данных
                builder.Append(Encoding.Unicode.GetString(data, 0, bytes));
            }
            while (socket.Available > 0); // количество байтов полученных из сети и доступных для чтения
            Console.WriteLine("ответ сервера: " + builder.ToString());
        }
        // адрес и порт сервера, к которому будем подключаться
        static string address = "127.0.0.1"; // адрес сервера
        static int port = 8005; // порт сервера

        static void Main(string[] args)
        {
            try
            {
                IPEndPoint ipPoint = new IPEndPoint(IPAddress.Parse(address), port); // конечная точка соед. (IP-адрес, номер порта)

                // 1. Создание сокета
                Socket socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);

                // 2. Подключение к серверу (удаленному хосту). Метод Connect
                socket.Connect(ipPoint);

                string hostName = Dns.GetHostName();
                IPAddress[] adresses = Dns.GetHostAddresses(hostName);
                string ipInfo = "IP: " + adresses[0].ToString(); // Берем первый адрес в списке

                // 2. Получаем MAC-адрес (первого активного адаптера)
                string macInfo = "MAC: Unknown";
                foreach (NetworkInterface nic in NetworkInterface.GetAllNetworkInterfaces())
                {
                    if (nic.OperationalStatus == OperationalStatus.Up)
                    {
                        macInfo = "MAC: " + nic.GetPhysicalAddress().ToString();
                        break;
                        }
                    }

                // 3. Отправка данных
                byte[] dataIp = Encoding.Unicode.GetBytes(ipInfo);
                socket.Send(dataIp);
                ServerResp(socket);

                byte[] dataMac = Encoding.Unicode.GetBytes(macInfo);
                socket.Send(dataMac);
                ServerResp(socket);
                socket.Send(Encoding.Unicode.GetBytes("Goodbye"));
                ServerResp(socket);

                // 5. Закрытие сокета
                socket.Shutdown(SocketShutdown.Both); // отключение передачи и приема на сокет
                socket.Close();  // закрываем сокет
            }
            catch (Exception ex)
            {
                Console.WriteLine(ex.Message);
            }
            Console.Read();
        }
    }
}

