<?php

namespace App\Http\Middleware;

use App\Models\User;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class EnsureUserHasRole
{
    /**
     * Handle an incoming request.
     *
     * @param  Closure(Request): (Response)  $next
     */
    public function handle(Request $request, Closure $next, string ...$roles): Response
    {
        $user = $request->user();

        if ($user !== null && ! $user->is_active) {
            return redirect()->route('account.inactive');
        }

        if ($user === null) {
            return redirect()->route('login');
        }

        if (! in_array($user->role, $roles, true)) {
            $redirectRoute = match ($user->role) {
                User::ROLE_CUSTOMER => 'account.orders.index',
                User::ROLE_OPERATOR, User::ROLE_OWNER, User::ROLE_ADMIN => 'dashboard',
                default => 'home',
            };

            return redirect()->route($redirectRoute)
                ->with('error', 'Akun ini tidak memiliki izin untuk mengakses halaman tersebut.');
        }

        return $next($request);
    }
}
