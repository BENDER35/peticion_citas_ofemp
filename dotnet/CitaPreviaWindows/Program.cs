using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace CitaPreviaWindows;

class Office
{
    [JsonPropertyName("id")]
    public string Id { get; set; } = "";

    [JsonPropertyName("nombre")]
    public string Nombre { get; set; } = "";

    [JsonPropertyName("direccion")]
    public string Direccion { get; set; } = "";

    [JsonPropertyName("codigo_postal")]
    public string CodigoPostal { get; set; } = "";

    [JsonPropertyName("municipio")]
    public string Municipio { get; set; } = "";

    [JsonPropertyName("provincia")]
    public string Provincia { get; set; } = "";

    [JsonPropertyName("tipo")]
    public string Tipo { get; set; } = "";

    [JsonPropertyName("url_detalle")]
    public string UrlDetalle { get; set; } = "";

    [JsonPropertyName("telefono")]
    public string Telefono { get; set; } = "";

    [JsonPropertyName("fuente")]
    public string Fuente { get; set; } = "";
}

class Program
{
    static int Main(string[] args)
    {
        // Determine repository root (three levels up from the bin directory)
        string? repoRoot = Environment.GetEnvironmentVariable("REPO_ROOT");
        if (string.IsNullOrEmpty(repoRoot))
        {
            var cur = Directory.GetCurrentDirectory();
            for (int i = 0; i < 4; i++) cur = Directory.GetParent(cur)!.FullName;
            repoRoot = cur;
        }
        string dataPath = Path.Combine(repoRoot, "src", "citaprevia", "data", "oficinas_sepe.json");

        if (!File.Exists(dataPath))
        {
            Console.WriteLine($"No se encontró el archivo de datos en: {dataPath}");
            Console.WriteLine("Ejecuta primero scripts/actualizar_oficinas.py o coloca el archivo JSON en la ruta indicada.");
            return 1;
        }

        string json = File.ReadAllText(dataPath);
        JsonSerializerOptions options = new() { PropertyNameCaseInsensitive = true };
        List<Office>? offices;
        try
        {
            using var doc = JsonDocument.Parse(json);
            offices = doc.RootElement.EnumerateArray()
                .Select(e => JsonSerializer.Deserialize<Office>(e.GetRawText(), options))
                .Where(o => o != null)
                .Cast<Office>()
                .ToList();
        }
        catch (Exception ex)
        {
            Console.WriteLine($"Error al parsear JSON: {ex.Message}");
            return 1;
        }

        if (offices == null || offices.Count == 0)
        {
            Console.WriteLine("No hay oficinas en el archivo JSON.");
            return 1;
        }

        // Parsear argumentos sencillos: --provincia, --texto, --limit N
        string? filtroProvincia = null;
        string? filtroTexto = null;
        int? listLimit = null;

        for (int i = 0; i < args.Length; i++)
        {
            if (args[i] == "--provincia" && i + 1 < args.Length)
                filtroProvincia = args[++i];
            else if (args[i] == "--texto" && i + 1 < args.Length)
                filtroTexto = args[++i];
            else if (args[i] == "--limit" && i + 1 < args.Length)
            {
                if (int.TryParse(args[++i], out int lim) && lim > 0) listLimit = lim;
            }
        }

        var filtradas = offices;
        if (filtroProvincia != null)
            filtradas = filtradas.Where(o =>
                string.Equals(o.Provincia, filtroProvincia, StringComparison.OrdinalIgnoreCase)).ToList();

        if (!string.IsNullOrEmpty(filtroTexto))
            filtradas = filtradas.Where(o =>
                o.Nombre.Contains(filtroTexto, StringComparison.OrdinalIgnoreCase) ||
                o.Direccion.Contains(filtroTexto, StringComparison.OrdinalIgnoreCase) ||
                o.Municipio.Contains(filtroTexto, StringComparison.OrdinalIgnoreCase)).ToList();

        if (listLimit.HasValue && listLimit.Value > 0)
            filtradas = filtradas.Take(listLimit.Value).ToList();

        Console.WriteLine($"Oficinas de empleo - SEPE (total cargadas: {offices.Count})");
        Console.WriteLine("================================================================");

        foreach (var office in filtradas)
        {
            Console.WriteLine($"\nNombre: {office.Nombre}");
            Console.WriteLine($"Provincia: {office.Provincia}");
            Console.WriteLine($"Municipio: {office.Municipio}");
            Console.WriteLine($"Código postal: {office.CodigoPostal}");
            Console.WriteLine($"Dirección: {office.Direccion}");
            Console.WriteLine($"Teléfono: {office.Telefono}");
            if (!string.IsNullOrEmpty(office.UrlDetalle))
            {
                Console.WriteLine($"URL cita previa: {office.UrlDetalle}");
            }
            else
            {
                Console.WriteLine("URL cita previa: (no disponible)");
            }
        }

        Console.WriteLine("\n================================================================");
        return 0;
    }
}
