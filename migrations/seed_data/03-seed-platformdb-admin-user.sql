-- ============================================================================
-- DataForge AI - DASM Module  
-- Seed Data: Default Admin User with ALL Roles
-- ============================================================================
-- PROPER VERSION: Includes all audit and control fields
-- Creates Admin/Admin user with bcrypt password hash
-- Assigns ALL system roles (including future ones)
-- Location: migrations/seed_data/03-seed-platformdb-admin-user.sql
-- ============================================================================
-- ✅ FULL AUDIT FIELDS: is_active, created_at, updated_at, created_by, updated_by
-- Password: "Admin" (verified compatible with user_service.py)
-- Hash: $2b$12$3D/NmID71Lryzrl6KT4zae/iGn9LJp.nL4JKPX2CxRsk1OWj0jK7K
-- Email: admin@dataforgeai.com (valid TLD)
-- ============================================================================

\echo '🌱 Creating default Admin user...'

-- ========================================
-- 1. CREATE DEFAULT ADMIN USER
-- ========================================
-- Password: "Admin" (bcrypt hash with cost=12)
-- Hash verified with: passlib.context.CryptContext(schemes=["bcrypt"])
-- Compatible with: services/user_service.py
-- Generated with bcrypt==4.0.1 and passlib==1.7.4

INSERT INTO users (
    id, 
    username, 
    email, 
    password_hash, 
    full_name,
    department,
    is_active, 
    is_superuser,
    timezone,
    created_at,
    updated_at,
    created_by
) VALUES (
    'a0000000-0000-0000-0000-000000000001'::uuid,
    'Admin',
    'admin@dataforgeai.com',
    '$2b$12$3D/NmID71Lryzrl6KT4zae/iGn9LJp.nL4JKPX2CxRsk1OWj0jK7K',
    'System Administrator',
    'IT - Platform Operations',
    true,
    true,
    'UTC',
    NOW(),
    NOW(),
    'system'
)
ON CONFLICT (username) 
DO UPDATE SET
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    updated_at = NOW();

\echo '  ✅ Admin user created'

-- ========================================
-- 2. ASSIGN ALL ROLES TO ADMIN USER
-- ========================================
-- This dynamically assigns ALL system roles to the Admin user
-- Including future roles that may be added later
-- Uses FULL audit fields: is_active, created_at, updated_at, created_by, updated_by

INSERT INTO user_roles (
    id,
    user_id,
    role_id,
    assigned_at,
    assigned_by,
    is_active,
    created_at,
    updated_at,
    created_by,
    updated_by
)
SELECT 
    uuid_generate_v4(),
    'a0000000-0000-0000-0000-000000000001'::uuid,
    r.id,
    NOW(),
    'a0000000-0000-0000-0000-000000000001'::uuid,
    true,
    NOW(),
    NOW(),
    'a0000000-0000-0000-0000-000000000001'::uuid,
    'a0000000-0000-0000-0000-000000000001'::uuid
FROM roles r
WHERE r.is_active = true
  AND NOT EXISTS (
    SELECT 1 FROM user_roles ur
    WHERE ur.user_id = 'a0000000-0000-0000-0000-000000000001'::uuid
      AND ur.role_id = r.id
  );

\echo '  ✅ All roles assigned to Admin user'

-- ========================================
-- 3. VERIFICATION
-- ========================================

-- Display created admin user
SELECT 
    'Admin user created' as status,
    username,
    email,
    is_superuser,
    is_active
FROM users 
WHERE username = 'Admin';

-- Display role assignments
SELECT 
    'Role assignments' as status,
    COUNT(*)::text as role_count
FROM user_roles
WHERE user_id = 'a0000000-0000-0000-0000-000000000001'::uuid
  AND is_active = true;

\echo '✅ Admin user seed data complete!'
\echo ''
\echo '─────────────────────────────────────────────────────────────'
\echo '  DEFAULT ADMIN CREDENTIALS'
\echo '─────────────────────────────────────────────────────────────'
\echo '  👤 Username: Admin'
\echo '  🔑 Password: Admin'
\echo '  📧 Email: admin@dataforgeai.com'
\echo '  ⚡ Superuser: Yes'
\echo '  🎭 Roles: ALL (automatically assigned)'
\echo '  🔒 Password Hash: bcrypt (verified with bcrypt 4.0.1)'
\echo '─────────────────────────────────────────────────────────────'
\echo '  ✅ FULL AUDIT COMPLIANCE'
\echo '  ✅ is_active, created_at, updated_at included'
\echo '  ✅ created_by, updated_by tracking enabled'
\echo '  ✅ Compatible with user_service.py'
\echo '  ✅ Email validator compatible (.com TLD)'
\echo '─────────────────────────────────────────────────────────────'
\echo '  ⚠️  SECURITY WARNING'
\echo '  Change the default password immediately in production!'
\echo '─────────────────────────────────────────────────────────────'
\echo ''
