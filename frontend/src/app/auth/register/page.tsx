"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Brain, Eye, EyeOff, Loader2, CheckCircle } from "lucide-react";
import { api } from "@/lib/api";
import toast from "react-hot-toast";

const schema = z.object({
  full_name: z.string().min(2, "Name is required"),
  email: z.string().email("Invalid email"),
  password: z.string()
    .min(8, "Minimum 8 characters")
    .regex(/[A-Z]/, "Must include uppercase")
    .regex(/[0-9]/, "Must include a number"),
  confirmPassword: z.string(),
  agreeToTerms: z.boolean().refine(Boolean, "You must agree to the terms"),
  agreeToRisk: z.boolean().refine(Boolean, "You must acknowledge the risk disclaimer"),
}).refine((d) => d.password === d.confirmPassword, {
  message: "Passwords do not match",
  path: ["confirmPassword"],
});

type FormData = z.infer<typeof schema>;

export default function RegisterPage() {
  const [showPassword, setShowPassword] = useState(false);
  const router = useRouter();

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (data: FormData) => {
    try {
      await api.post("/auth/register", {
        email: data.email,
        password: data.password,
        full_name: data.full_name,
      });
      toast.success("Account created! Please check your email to verify.");
      router.push("/auth/login");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || "Registration failed. Try again.");
    }
  };

  return (
    <div className="min-h-screen bg-gray-950 flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-2 mb-3">
            <Brain className="h-10 w-10 text-blue-500" />
            <span className="text-2xl font-bold text-white">AI Trading</span>
          </div>
          <p className="text-gray-500 text-sm">Create your free account</p>
        </div>

        <div className="card p-8">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Full Name</label>
              <input {...register("full_name")} type="text" placeholder="John Smith" className="input-field" />
              {errors.full_name && <p className="text-xs text-red-400 mt-1">{errors.full_name.message}</p>}
            </div>

            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Email</label>
              <input {...register("email")} type="email" placeholder="you@example.com" className="input-field" />
              {errors.email && <p className="text-xs text-red-400 mt-1">{errors.email.message}</p>}
            </div>

            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Password</label>
              <div className="relative">
                <input
                  {...register("password")}
                  type={showPassword ? "text" : "password"}
                  placeholder="••••••••"
                  className="input-field pr-10"
                />
                <button type="button" onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300">
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && <p className="text-xs text-red-400 mt-1">{errors.password.message}</p>}
            </div>

            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Confirm Password</label>
              <input {...register("confirmPassword")} type="password" placeholder="••••••••" className="input-field" />
              {errors.confirmPassword && <p className="text-xs text-red-400 mt-1">{errors.confirmPassword.message}</p>}
            </div>

            {/* Legal acknowledgements */}
            <div className="space-y-3 pt-2">
              <label className="flex items-start gap-3 cursor-pointer">
                <input {...register("agreeToRisk")} type="checkbox" className="mt-1 h-4 w-4" />
                <span className="text-xs text-gray-400">
                  <strong className="text-white">Risk Disclaimer:</strong> I understand that
                  AI-generated signals are for informational purposes only, not financial advice.
                  Trading involves substantial risk of loss and I may lose my investment.
                </span>
              </label>
              {errors.agreeToRisk && <p className="text-xs text-red-400">{errors.agreeToRisk.message}</p>}

              <label className="flex items-start gap-3 cursor-pointer">
                <input {...register("agreeToTerms")} type="checkbox" className="mt-1 h-4 w-4" />
                <span className="text-xs text-gray-400">
                  I agree to the{" "}
                  <a href="#" className="text-blue-500 hover:underline">Terms of Service</a>{" "}
                  and{" "}
                  <a href="#" className="text-blue-500 hover:underline">Privacy Policy</a>
                </span>
              </label>
              {errors.agreeToTerms && <p className="text-xs text-red-400">{errors.agreeToTerms.message}</p>}
            </div>

            <button type="submit" disabled={isSubmitting} className="btn-primary w-full justify-center py-2.5 gap-2 mt-2">
              {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle className="h-4 w-4" />}
              {isSubmitting ? "Creating account..." : "Create Free Account"}
            </button>
          </form>

          <div className="mt-5 text-center text-sm text-gray-500">
            Already have an account?{" "}
            <Link href="/auth/login" className="text-blue-500 hover:underline">Sign in</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
