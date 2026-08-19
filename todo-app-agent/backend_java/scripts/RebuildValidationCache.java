import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.File;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Rebuild the validation cache file (.cache/validation.json).
 * Mirrors: backend/scripts/rebuild_validation_cache.py
 *
 * Run from backend_java/ directory:
 *   java -cp target/todo-app-java-1.0.0.jar scripts/RebuildValidationCache.java
 *
 * Or compile standalone:
 *   javac -cp target/todo-app-java-1.0.0.jar scripts/RebuildValidationCache.java
 *   java  -cp target/todo-app-java-1.0.0.jar:scripts RebuildValidationCache
 */
class RebuildValidationCache {
    public static void main(String[] args) throws Exception {
        // Resolve .cache directory relative to backend_java/
        String cwd = System.getProperty("user.dir");
        File cacheDir  = new File(cwd, ".cache");
        File cacheFile = new File(cacheDir, "validation.json");

        cacheDir.mkdirs();

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("version", 1);
        payload.put("rebuilt_at", Instant.now().toString());

        new ObjectMapper().writerWithDefaultPrettyPrinter().writeValue(cacheFile, payload);
        System.out.println("Rebuilt validation cache: " + cacheFile.getAbsolutePath());
    }
}
