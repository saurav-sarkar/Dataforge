import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const API_URL = process.env.API_URL ?? 'http://localhost:8000';

async function globalTeardown() {
  const authDir = join(__dirname, '.auth');
  const projectFile = join(authDir, 'test-project.json');

  // Clean up test project if it was created
  if (fs.existsSync(projectFile)) {
    try {
      const { id } = JSON.parse(fs.readFileSync(projectFile, 'utf-8'));
      const authFile = join(authDir, 'user.json');
      if (fs.existsSync(authFile)) {
        const storageState = JSON.parse(fs.readFileSync(authFile, 'utf-8'));
        const token = storageState.origins?.[0]?.localStorage?.find(
          (item: { name: string }) => item.name === 'auth_token'
        )?.value;

        if (token && id) {
          await fetch(`${API_URL}/api/v1/projects/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` },
          });
        }
      }
    } catch {
      console.warn('[global-teardown] Could not clean up test project');
    }

    fs.unlinkSync(projectFile);
  }
}

export default globalTeardown;
